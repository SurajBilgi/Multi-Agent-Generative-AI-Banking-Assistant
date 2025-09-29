"""
Async Agent Manager for High-Performance Multi-Agent Operations

Features:
- Async agent operations
- Connection pooling for external APIs
- Intelligent caching integration
- Performance monitoring
- Error handling and retries
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import time

import aiohttp
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

from api.database import DatabaseManager
from api.cache import CacheManager, CacheKeyBuilder
from config import OPENAI_API_KEY, MODEL_CONFIG

logger = logging.getLogger(__name__)


class AsyncDatabaseAgent:
    """Async version of DatabaseAgent with enhanced performance"""

    def __init__(self, db_manager: DatabaseManager, cache_manager: CacheManager):
        self.db_manager = db_manager
        self.cache_manager = cache_manager
        self.llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=MODEL_CONFIG["llm_model"],
            temperature=MODEL_CONFIG["temperature"],
            max_tokens=MODEL_CONFIG["max_tokens"],
        )
        self._setup_nl2sql_chain()

        # Performance tracking
        self.stats = {
            "queries_processed": 0,
            "cache_hits": 0,
            "avg_response_time": 0.0,
            "errors": 0,
        }

    def _setup_nl2sql_chain(self):
        """Setup the Natural Language to SQL conversion chain"""
        nl2sql_prompt = PromptTemplate(
            input_variables=["query", "schema"],
            template="""
            You are an expert SQL query generator for a banking database.
            
            Database Schema:
            - users table: id, name, email, credit_score (300-850), income, 
              employment_status, employment_length_months, spending_pattern
            - transactions table: id, user_id, amount, category, 
              transaction_date, description
            - credit_cards table: id, user_id, card_type, credit_limit, 
              current_balance, issue_date, status
            - user_eligibility view: all user columns plus total_spending, 
              transaction_count, recommended_card
            
            Credit Card Eligibility Rules:
            - Classic: Credit score >= 650, Income >= $25,000
            - Gold: Credit score >= 700, Income >= $50,000
            - Platinum: Credit score >= 750, Income >= $75,000
            - Elite: Credit score >= 780, Income >= $100,000
            
            User Query: {query}
            
            Convert the user's natural language query into a proper 
            PostgreSQL SELECT query.
            
            Rules:
            1. Only SELECT queries (no INSERT, UPDATE, DELETE, etc.)
            2. Use proper table joins when needed
            3. Use user_eligibility view for eligibility questions
            4. Format the query properly with SQL syntax
            5. Match users by name or email when specified
            
            SQL Query:
            """,
        )

        self.nl2sql_chain = LLMChain(llm=self.llm, prompt=nl2sql_prompt, verbose=False)

    async def nl_to_sql(
        self, nl_query: str, user_context: Optional[Dict] = None
    ) -> str:
        """Convert natural language query to SQL asynchronously"""
        try:
            # Add user context to the query if available
            if user_context and "email" in user_context:
                nl_query += f" (for user with email: {user_context['email']})"

            # Run the chain asynchronously
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.nl2sql_chain.run(
                    query=nl_query, schema="Banking database schema"
                ),
            )

            # Extract SQL from result
            import re

            sql_match = re.search(r"(SELECT.*?;)", result, re.DOTALL | re.IGNORECASE)
            if sql_match:
                return sql_match.group(1).strip()
            else:
                sql_match = re.search(r"(SELECT.*)", result, re.DOTALL | re.IGNORECASE)
                if sql_match:
                    sql = sql_match.group(1).strip()
                    if not sql.endswith(";"):
                        sql += ";"
                    return sql
                else:
                    return result.strip()

        except Exception as e:
            raise Exception(f"Error converting NL to SQL: {str(e)}")

    async def process_query(
        self, nl_query: str, user_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Process natural language database query asynchronously"""
        start_time = time.time()

        try:
            # Check cache first
            cache_key = CacheKeyBuilder.db_query_key(nl_query, user_context)
            cached_result = await self.cache_manager.get(cache_key)

            if cached_result:
                self.stats["cache_hits"] += 1
                self.stats["queries_processed"] += 1
                return cached_result

            # Convert NL to SQL
            sql_query = await self.nl_to_sql(nl_query, user_context)

            # Validate SQL
            validation = await self.db_manager.validate_sql(sql_query)
            if not validation["valid"]:
                return {
                    "success": False,
                    "error": validation["error"],
                    "sql_query": sql_query,
                }

            # Execute SQL
            results = await self.db_manager.execute_query(sql_query)

            # Format response
            response = {
                "success": True,
                "message": f"Found {len(results)} result(s)",
                "sql_query": sql_query,
                "results": results,
                "count": len(results),
            }

            # Cache successful results
            if results:
                await self.cache_manager.set(cache_key, response, expire=300)

            # Update stats
            self.stats["queries_processed"] += 1
            response_time = time.time() - start_time
            self._update_avg_response_time(response_time)

            return response

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Database query processing error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "sql_query": sql_query if "sql_query" in locals() else None,
            }

    async def get_user_eligibility(self, user_email: str) -> Dict[str, Any]:
        """Get credit card eligibility asynchronously"""
        try:
            # Check cache first
            cache_key = CacheKeyBuilder.eligibility_key(user_email)
            cached_result = await self.cache_manager.get(cache_key)

            if cached_result:
                self.stats["cache_hits"] += 1
                return cached_result

            query = """
            SELECT 
                name, email, credit_score, income, employment_status,
                spending_pattern, recommended_card, total_spending,
                transaction_count
            FROM user_eligibility 
            WHERE email = :email
            """

            results = await self.db_manager.execute_query(query, {"email": user_email})

            if not results:
                return {"success": False, "error": "User not found"}

            user_data = results[0]
            explanation = self._generate_eligibility_explanation(user_data)

            response = {
                "success": True,
                "user_data": user_data,
                "eligibility_explanation": explanation,
            }

            # Cache for 10 minutes
            await self.cache_manager.set(cache_key, response, expire=600)

            return response

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"Eligibility check error: {str(e)}")
            return {"success": False, "error": str(e)}

    def _generate_eligibility_explanation(self, user_data: Dict) -> str:
        """Generate detailed explanation for credit card eligibility"""
        credit_score = user_data.get("credit_score", 0)
        income = user_data.get("income", 0)
        recommended_card = user_data.get("recommended_card", "None")

        explanation = (
            f"Based on your credit score of {credit_score} and "
            f"annual income of ${income:,.2f}, "
        )

        if recommended_card == "Elite":
            explanation += (
                "you qualify for our Elite card, which offers "
                "the highest rewards and premium benefits."
            )
        elif recommended_card == "Platinum":
            explanation += (
                "you qualify for our Platinum card, which "
                "offers excellent rewards and travel benefits."
            )
        elif recommended_card == "Gold":
            explanation += (
                "you qualify for our Gold card, which offers "
                "good rewards and additional benefits."
            )
        elif recommended_card == "Classic":
            explanation += (
                "you qualify for our Classic card, which is "
                "perfect for building credit history."
            )
        else:
            explanation += (
                "you do not currently meet the minimum "
                "requirements for our credit cards."
            )

        return explanation

    def _update_avg_response_time(self, response_time: float):
        """Update average response time"""
        if self.stats["queries_processed"] == 1:
            self.stats["avg_response_time"] = response_time
        else:
            # Moving average
            self.stats["avg_response_time"] = (
                self.stats["avg_response_time"] * (self.stats["queries_processed"] - 1)
                + response_time
            ) / self.stats["queries_processed"]


class AsyncRAGAgent:
    """Async version of RAG Agent with enhanced performance"""

    def __init__(self, cache_manager: CacheManager):
        self.cache_manager = cache_manager
        self.llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=MODEL_CONFIG["llm_model"],
            temperature=MODEL_CONFIG["temperature"],
            max_tokens=MODEL_CONFIG["max_tokens"],
        )
        self._setup_qa_chain()

        # We'll load the RAG components asynchronously
        self.vector_store = None
        self.document_chunks = []
        self.embedding_model = None

        # Performance tracking
        self.stats = {
            "queries_processed": 0,
            "cache_hits": 0,
            "avg_response_time": 0.0,
            "errors": 0,
        }

    def _setup_qa_chain(self):
        """Setup the Question Answering chain"""
        qa_prompt = PromptTemplate(
            input_variables=["context", "question"],
            template="""
            You are a helpful banking assistant with access to 
            comprehensive bank policies and credit card information.
            
            Context from knowledge base:
            {context}
            
            Customer Question: {question}
            
            Instructions:
            1. Answer the question based primarily on the provided context
            2. Be specific about credit card features, requirements, and benefits
            3. Include relevant policy details and numbers when available
            4. If the context doesn't contain enough information, say so
            5. Be helpful and professional in your response
            
            Answer:
            """,
        )

        self.qa_chain = LLMChain(llm=self.llm, prompt=qa_prompt, verbose=False)

    async def initialize(self):
        """Initialize RAG components asynchronously"""
        try:
            # Import here to avoid circular imports
            from sentence_transformers import SentenceTransformer
            import faiss
            import numpy as np
            from langchain_text_splitters import CharacterTextSplitter
            from config import KNOWLEDGE_BASE_PATH

            # Load embedding model
            self.embedding_model = await asyncio.get_event_loop().run_in_executor(
                None, lambda: SentenceTransformer("all-MiniLM-L6-v2")
            )

            # Load and process documents
            documents = await self._load_documents(KNOWLEDGE_BASE_PATH)
            if documents:
                self.document_chunks = await self._chunk_documents(documents)

                # Create embeddings
                chunk_texts = [chunk["content"] for chunk in self.document_chunks]
                embeddings = await self._create_embeddings(chunk_texts)

                if embeddings.size > 0:
                    # Build vector store
                    dimension = embeddings.shape[1]
                    self.vector_store = faiss.IndexFlatL2(dimension)
                    self.vector_store.add(embeddings)

                    logger.info(
                        f"✅ RAG initialized: {len(documents)} documents, {len(self.document_chunks)} chunks"
                    )
                else:
                    logger.error("Failed to create embeddings")
            else:
                logger.error("No documents loaded for RAG")

        except Exception as e:
            logger.error(f"RAG initialization error: {str(e)}")
            raise

    async def _load_documents(self, file_path: str) -> List[str]:
        """Load documents from file asynchronously"""
        try:

            def load_file():
                with open(file_path, "r", encoding="utf-8") as file:
                    content = file.read()

                sections = content.split("===")
                documents = []

                for section in sections:
                    section = section.strip()
                    if section and len(section) > 50:
                        documents.append(section)

                return documents

            return await asyncio.get_event_loop().run_in_executor(None, load_file)

        except Exception as e:
            logger.error(f"Error loading documents: {str(e)}")
            return []

    async def _chunk_documents(self, documents: List[str]) -> List[Dict[str, Any]]:
        """Chunk documents asynchronously"""
        try:

            def chunk_docs():
                from langchain_text_splitters import CharacterTextSplitter

                text_splitter = CharacterTextSplitter(
                    chunk_size=1000, chunk_overlap=200, separator="\n"
                )

                chunks = []
                for doc_id, document in enumerate(documents):
                    doc_chunks = text_splitter.split_text(document)

                    for chunk_id, chunk in enumerate(doc_chunks):
                        chunks.append(
                            {
                                "content": chunk,
                                "doc_id": doc_id,
                                "chunk_id": chunk_id,
                                "metadata": {
                                    "source": f"doc_{doc_id}_chunk_{chunk_id}",
                                    "length": len(chunk),
                                },
                            }
                        )

                return chunks

            return await asyncio.get_event_loop().run_in_executor(None, chunk_docs)

        except Exception as e:
            logger.error(f"Error chunking documents: {str(e)}")
            return []

    async def _create_embeddings(self, texts: List[str]):
        """Create embeddings asynchronously"""
        try:

            def create_emb():
                embeddings = self.embedding_model.encode(texts)
                return np.array(embeddings).astype("float32")

            return await asyncio.get_event_loop().run_in_executor(None, create_emb)

        except Exception as e:
            logger.error(f"Error creating embeddings: {str(e)}")
            return np.array([])

    async def process_query(self, query: str) -> Dict[str, Any]:
        """Process RAG query asynchronously"""
        start_time = time.time()

        try:
            # Check cache first
            cache_key = CacheKeyBuilder.rag_key(query)
            cached_result = await self.cache_manager.get(cache_key)

            if cached_result:
                self.stats["cache_hits"] += 1
                self.stats["queries_processed"] += 1
                return cached_result

            # Retrieve relevant documents
            relevant_chunks = await self._retrieve_relevant_docs(query, top_k=5)

            if not relevant_chunks:
                return {
                    "success": False,
                    "error": "No relevant information found in knowledge base",
                    "answer": "I don't have enough information to answer your question.",
                }

            # Generate answer
            answer = await self._generate_answer(query, relevant_chunks)

            # Prepare response
            sources = [chunk["metadata"]["source"] for chunk in relevant_chunks]

            response = {
                "success": True,
                "answer": answer,
                "sources": sources,
                "num_sources": len(relevant_chunks),
                "query": query,
            }

            # Cache for 30 minutes
            await self.cache_manager.set(cache_key, response, expire=1800)

            # Update stats
            self.stats["queries_processed"] += 1
            response_time = time.time() - start_time
            self._update_avg_response_time(response_time)

            return response

        except Exception as e:
            self.stats["errors"] += 1
            logger.error(f"RAG query processing error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "answer": "I apologize, but I encountered an error while processing your question.",
            }

    async def _retrieve_relevant_docs(self, query: str, top_k: int = 5) -> List[Dict]:
        """Retrieve relevant documents asynchronously"""
        try:
            if not self.vector_store or not self.document_chunks:
                return []

            def search_docs():
                import numpy as np

                # Create query embedding
                query_embedding = self.embedding_model.encode([query])
                query_embedding = np.array(query_embedding).astype("float32")

                # Search for similar documents
                distances, indices = self.vector_store.search(query_embedding, top_k)

                # Get relevant chunks
                relevant_chunks = []
                for i, idx in enumerate(indices[0]):
                    if idx < len(self.document_chunks):
                        chunk = self.document_chunks[idx].copy()
                        chunk["similarity_score"] = float(distances[0][i])
                        relevant_chunks.append(chunk)

                return relevant_chunks

            return await asyncio.get_event_loop().run_in_executor(None, search_docs)

        except Exception as e:
            logger.error(f"Error retrieving documents: {str(e)}")
            return []

    async def _generate_answer(self, query: str, context_chunks: List[Dict]) -> str:
        """Generate answer using LLM asynchronously"""
        try:
            # Combine context chunks
            context = "\n\n".join([chunk["content"] for chunk in context_chunks])

            # Limit context length
            if len(context) > 3000:
                context = context[:3000] + "..."

            # Generate answer asynchronously
            answer = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.qa_chain.run(context=context, question=query)
            )

            return answer.strip()

        except Exception as e:
            logger.error(f"Answer generation error: {str(e)}")
            return f"Error generating answer: {str(e)}"

    async def get_card_info(self, card_type: str) -> Dict[str, Any]:
        """Get card information using RAG"""
        query = f"What are the benefits and features of the {card_type} credit card?"
        return await self.process_query(query)

    def _update_avg_response_time(self, response_time: float):
        """Update average response time"""
        if self.stats["queries_processed"] == 1:
            self.stats["avg_response_time"] = response_time
        else:
            self.stats["avg_response_time"] = (
                self.stats["avg_response_time"] * (self.stats["queries_processed"] - 1)
                + response_time
            ) / self.stats["queries_processed"]


class AsyncAgentManager:
    """High-performance async agent manager"""

    def __init__(self, db_manager: DatabaseManager, cache_manager: CacheManager):
        self.db_manager = db_manager
        self.cache_manager = cache_manager

        # Initialize agents
        self.db_agent = AsyncDatabaseAgent(db_manager, cache_manager)
        self.rag_agent = AsyncRAGAgent(cache_manager)

        # Routing LLM
        self.routing_llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=MODEL_CONFIG["llm_model"],
            temperature=0.1,
            max_tokens=100,
        )

        self._setup_routing_chain()

        # Performance tracking
        self.stats = {
            "total_queries": 0,
            "db_queries": 0,
            "rag_queries": 0,
            "routing_errors": 0,
            "avg_response_time": 0.0,
        }

    def _setup_routing_chain(self):
        """Setup query routing chain"""
        routing_prompt = PromptTemplate(
            input_variables=["query"],
            template="""
            You are a banking assistant query router. Determine which agent should handle the query.
            
            Available Agents:
            1. DATABASE - User-specific data, eligibility, transactions, account info
            2. RAG - General knowledge, policies, card benefits, FAQs
            
            Query: {query}
            
            Guidelines:
            - If asking about "my", "I", or specific user data → DATABASE
            - If asking about general information, policies, benefits → RAG
            
            Respond with exactly one word: DATABASE or RAG
            
            Agent:
            """,
        )

        self.routing_chain = LLMChain(
            llm=self.routing_llm, prompt=routing_prompt, verbose=False
        )

    async def initialize(self):
        """Initialize all agents"""
        try:
            await self.rag_agent.initialize()
            logger.info("✅ Agent manager initialized")
        except Exception as e:
            logger.error(f"Agent manager initialization error: {str(e)}")
            raise

    async def route_query(self, query: str) -> str:
        """Route query to appropriate agent"""
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.routing_chain.run(query=query)
            )

            agent_type = result.strip().upper()

            if agent_type in ["DATABASE", "RAG"]:
                return agent_type
            else:
                return "RAG"  # Default to RAG

        except Exception as e:
            self.stats["routing_errors"] += 1
            logger.error(f"Routing error: {str(e)}")
            return "RAG"  # Safe default

    async def process_query(
        self, query: str, user_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Process query through appropriate agent"""
        start_time = time.time()

        try:
            # Route query
            agent_type = await self.route_query(query)

            # Process with appropriate agent
            if agent_type == "DATABASE":
                result = await self.db_agent.process_query(query, user_context)
                self.stats["db_queries"] += 1
            else:
                result = await self.rag_agent.process_query(query)
                self.stats["rag_queries"] += 1

            # Add metadata
            result["agent_used"] = f"{agent_type.title()} Agent"
            result["processing_time"] = time.time() - start_time

            # Update stats
            self.stats["total_queries"] += 1
            self._update_avg_response_time(time.time() - start_time)

            return result

        except Exception as e:
            logger.error(f"Query processing error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "answer": "I apologize, but I encountered an error processing your request.",
            }

    async def get_user_eligibility(self, user_email: str) -> Dict[str, Any]:
        """Get user eligibility through database agent"""
        return await self.db_agent.get_user_eligibility(user_email)

    async def search_knowledge_base(self, query: str) -> Dict[str, Any]:
        """Search knowledge base through RAG agent"""
        return await self.rag_agent.process_query(query)

    async def get_card_info(self, card_type: str) -> Dict[str, Any]:
        """Get card information through RAG agent"""
        return await self.rag_agent.get_card_info(card_type)

    async def execute_direct_sql(self, sql_query: str) -> Dict[str, Any]:
        """Execute direct SQL query"""
        try:
            validation = await self.db_manager.validate_sql(sql_query)
            if not validation["valid"]:
                return {
                    "success": False,
                    "error": validation["error"],
                    "sql_query": sql_query,
                }

            results = await self.db_manager.execute_query(sql_query)

            return {
                "success": True,
                "results": results,
                "count": len(results),
                "sql_query": sql_query,
            }

        except Exception as e:
            logger.error(f"Direct SQL execution error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "sql_query": sql_query,
            }

    async def process_database_query(
        self, query: str, user_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Process database query through database agent"""
        return await self.db_agent.process_query(query, user_context)

    async def handle_data_management(
        self, operation: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle data management operations"""
        try:
            if operation == "insert_user":
                return await self._insert_user(data)
            elif operation == "update_user":
                return await self._update_user(data)
            elif operation == "insert_transaction":
                return await self._insert_transaction(data)
            else:
                return {"success": False, "error": f"Unknown operation: {operation}"}

        except Exception as e:
            logger.error(f"Data management error: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _insert_user(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert new user"""
        try:
            query = """
            INSERT INTO users (name, email, credit_score, income, employment_status, 
                             employment_length_months, spending_pattern)
            VALUES (:name, :email, :credit_score, :income, :employment_status,
                    :employment_length_months, :spending_pattern)
            RETURNING id
            """

            result = await self.db_manager.execute_query(query, data)

            if result:
                # Invalidate relevant caches
                await self.cache_manager.invalidate_pattern(f"*{data['email']}*")

                return {
                    "success": True,
                    "message": "User created successfully",
                    "created_id": result[0]["id"],
                }
            else:
                return {"success": False, "error": "Failed to create user"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _update_user(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing user"""
        try:
            # Build dynamic update query
            update_fields = []
            params = {"email": data["email"]}

            for field in [
                "name",
                "credit_score",
                "income",
                "employment_status",
                "employment_length_months",
                "spending_pattern",
            ]:
                if field in data:
                    update_fields.append(f"{field} = :{field}")
                    params[field] = data[field]

            if not update_fields:
                return {"success": False, "error": "No fields to update"}

            query = f"""
            UPDATE users 
            SET {', '.join(update_fields)}, last_updated = CURRENT_TIMESTAMP
            WHERE email = :email
            """

            await self.db_manager.execute_query(query, params)

            # Invalidate relevant caches
            await self.cache_manager.invalidate_pattern(f"*{data['email']}*")

            return {"success": True, "message": "User updated successfully"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _insert_transaction(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert new transaction"""
        try:
            # Get user ID from email
            user = await self.db_manager.get_user_by_email(data["user_email"])
            if not user:
                return {"success": False, "error": "User not found"}

            query = """
            INSERT INTO transactions (user_id, amount, category, description, transaction_date)
            VALUES (:user_id, :amount, :category, :description, 
                    COALESCE(:transaction_date, CURRENT_TIMESTAMP))
            RETURNING id
            """

            params = {
                "user_id": user["id"],
                "amount": data["amount"],
                "category": data["category"],
                "description": data.get("description"),
                "transaction_date": data.get("transaction_date"),
            }

            result = await self.db_manager.execute_query(query, params)

            if result:
                # Invalidate relevant caches
                await self.cache_manager.invalidate_pattern(f"*{data['user_email']}*")

                return {
                    "success": True,
                    "message": "Transaction created successfully",
                    "created_id": result[0]["id"],
                }
            else:
                return {"success": False, "error": "Failed to create transaction"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_avg_response_time(self, response_time: float):
        """Update average response time"""
        if self.stats["total_queries"] == 1:
            self.stats["avg_response_time"] = response_time
        else:
            self.stats["avg_response_time"] = (
                self.stats["avg_response_time"] * (self.stats["total_queries"] - 1)
                + response_time
            ) / self.stats["total_queries"]

    async def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive agent statistics"""
        return {
            "agent_manager": self.stats,
            "database_agent": self.db_agent.stats,
            "rag_agent": self.rag_agent.stats,
            "cache_stats": await self.cache_manager.get_stats(),
        }

    async def cleanup(self):
        """Clean up agent resources"""
        try:
            # Cleanup will be handled by individual managers
            logger.info("Agent manager cleanup complete")
        except Exception as e:
            logger.error(f"Error during agent cleanup: {str(e)}")
