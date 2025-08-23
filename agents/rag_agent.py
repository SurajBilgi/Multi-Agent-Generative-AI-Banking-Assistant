"""
RAG Agent for handling bank knowledge base queries
"""

from typing import List, Dict, Any
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import CharacterTextSplitter
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from config import KNOWLEDGE_BASE_PATH, OPENAI_API_KEY, MODEL_CONFIG


class RAGAgent:
    """
    Agent responsible for handling knowledge base queries using RAG
    """

    def __init__(self):
        self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        self.llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=MODEL_CONFIG["llm_model"],
            temperature=MODEL_CONFIG["temperature"],
            max_tokens=MODEL_CONFIG["max_tokens"],
        )
        self.vector_store = None
        self.documents = []
        self.document_chunks = []
        self._setup_qa_chain()
        self._load_and_index_documents()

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
            6. For eligibility questions, mention specific requirements
            7. For benefits questions, provide detailed feature lists
            
            Answer:
            """,
        )

        self.qa_chain = LLMChain(llm=self.llm, prompt=qa_prompt, verbose=True)

    def load_documents(self, file_path: str) -> List[str]:
        """
        Load documents from file

        Args:
            file_path (str): Path to the knowledge base file

        Returns:
            List[str]: List of document contents
        """
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()

            # Split by sections (using === as section delimiter)
            sections = content.split("===")
            documents = []

            for section in sections:
                section = section.strip()
                # Only keep substantial sections
                if section and len(section) > 50:
                    documents.append(section)

            return documents

        except FileNotFoundError:
            print(f"Knowledge base file not found: {file_path}")
            return []
        except Exception as e:
            print(f"Error loading documents: {str(e)}")
            return []

    def chunk_documents(self, documents: List[str]) -> List[Dict[str, Any]]:
        """
        Split documents into chunks for better retrieval

        Args:
            documents (List[str]): List of documents

        Returns:
            List[Dict]: List of document chunks with metadata
        """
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

    def create_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Create embeddings for text chunks

        Args:
            texts (List[str]): List of text chunks

        Returns:
            np.ndarray: Array of embeddings
        """
        try:
            embeddings = self.embedding_model.encode(texts)
            return np.array(embeddings).astype("float32")
        except Exception as e:
            print(f"Error creating embeddings: {str(e)}")
            return np.array([])

    def build_vector_store(self, embeddings: np.ndarray) -> faiss.Index:
        """
        Build FAISS vector store from embeddings

        Args:
            embeddings (np.ndarray): Array of embeddings

        Returns:
            faiss.Index: FAISS index
        """
        try:
            # Create FAISS index
            dimension = embeddings.shape[1]
            index = faiss.IndexFlatL2(dimension)
            index.add(embeddings)
            return index
        except Exception as e:
            print(f"Error building vector store: {str(e)}")
            return None

    def _load_and_index_documents(self):
        """Load documents and create vector index"""

        # Step 1: Load documents
        self.documents = self.load_documents(KNOWLEDGE_BASE_PATH)
        print(f"Loaded {len(self.documents)} documents")

        if not self.documents:
            print("No documents loaded. RAG functionality will be limited.")
            return

        # Step 2: Chunk documents
        self.document_chunks = self.chunk_documents(self.documents)
        print(f"Created {len(self.document_chunks)} chunks")

        # Step 3: Create embeddings
        chunk_texts = [chunk["content"] for chunk in self.document_chunks]
        embeddings = self.create_embeddings(chunk_texts)

        if embeddings.size == 0:
            print("Failed to create embeddings")
            return

        # Step 4: Build vector store
        self.vector_store = self.build_vector_store(embeddings)

        if self.vector_store:
            print("Vector store created successfully")
        else:
            print("Failed to create vector store")

    def retrieve_relevant_docs(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Retrieve relevant documents for a query

        Args:
            query (str): User query
            top_k (int): Number of documents to retrieve

        Returns:
            List[Dict]: List of relevant document chunks
        """
        try:
            if not self.vector_store or not self.document_chunks:
                return []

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

        except Exception as e:
            print(f"Error retrieving documents: {str(e)}")
            return []

    def generate_answer(self, query: str, context_chunks: List[Dict]) -> str:
        """
        Generate answer using LLM with retrieved context

        Args:
            query (str): User query
            context_chunks (List[Dict]): Retrieved context chunks

        Returns:
            str: Generated answer
        """
        try:
            # Combine context chunks
            context = "\n\n".join([chunk["content"] for chunk in context_chunks])

            # Limit context length to avoid token limits
            if len(context) > 3000:
                context = context[:3000] + "..."

            # Generate answer
            answer = self.qa_chain.run(context=context, question=query)

            return answer.strip()

        except Exception as e:
            return f"Error generating answer: {str(e)}"

    def process_query(self, query: str) -> Dict[str, Any]:
        """
        Main method to process RAG queries

        Args:
            query (str): User query

        Returns:
            Dict containing answer and metadata
        """
        try:
            # Step 1: Retrieve relevant documents
            relevant_chunks = self.retrieve_relevant_docs(query, top_k=5)

            if not relevant_chunks:
                return {
                    "success": False,
                    "error": "No relevant information found in knowledge base",
                    "answer": (
                        "I don't have enough information to answer "
                        "your question. Please contact customer service."
                    ),
                }

            # Step 2: Generate answer
            answer = self.generate_answer(query, relevant_chunks)

            # Step 3: Prepare response
            sources = [chunk["metadata"]["source"] for chunk in relevant_chunks]

            return {
                "success": True,
                "answer": answer,
                "sources": sources,
                "num_sources": len(relevant_chunks),
                "query": query,
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "answer": (
                    "I apologize, but I encountered an error while "
                    "processing your question. Please try again."
                ),
            }

    def get_card_benefits(self, card_type: str) -> Dict[str, Any]:
        """
        Get specific benefits for a credit card type

        Args:
            card_type (str): Type of credit card (Classic, Gold, Platinum, Elite)

        Returns:
            Dict containing card benefits information
        """
        query = (
            f"What are the benefits and features of the " f"{card_type} credit card?"
        )
        return self.process_query(query)

    def get_eligibility_criteria(self, card_type: str = None) -> Dict[str, Any]:
        """
        Get eligibility criteria for credit cards

        Args:
            card_type (str, optional): Specific card type to query

        Returns:
            Dict containing eligibility information
        """
        if card_type:
            query = (
                f"What are the eligibility requirements for the "
                f"{card_type} credit card?"
            )
        else:
            query = "What are the eligibility requirements for credit cards?"

        return self.process_query(query)

    def get_policies_info(self, topic: str) -> Dict[str, Any]:
        """
        Get information about bank policies

        Args:
            topic (str): Policy topic (interest rates, fees, etc.)

        Returns:
            Dict containing policy information
        """
        query = f"What are the bank policies regarding {topic}?"
        return self.process_query(query)

    def search_faqs(self, question: str) -> Dict[str, Any]:
        """
        Search frequently asked questions

        Args:
            question (str): User question

        Returns:
            Dict containing FAQ answer
        """
        # First try exact FAQ search
        faq_query = f"FAQ: {question}"
        result = self.process_query(faq_query)

        # If no good FAQ match, try general search
        if not result.get("success", False):
            result = self.process_query(question)

        return result
