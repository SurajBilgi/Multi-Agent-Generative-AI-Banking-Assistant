"""
Supervisor Agent for orchestrating multi-agent banking assistant
"""

from typing import Dict, Any, Literal, List
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field
from agents.db_agent import DatabaseAgent
from agents.rag_agent import RAGAgent
from config import OPENAI_API_KEY, MODEL_CONFIG


class AgentState(BaseModel):
    """State object for the multi-agent system"""

    query: str = Field(description="User query")
    agent_type: str = Field(default="", description="Selected agent type")
    user_context: Dict[str, Any] = Field(default_factory=dict)
    db_response: Dict[str, Any] = Field(default_factory=dict)
    rag_response: Dict[str, Any] = Field(default_factory=dict)
    final_response: Dict[str, Any] = Field(default_factory=dict)
    messages: List[str] = Field(default_factory=list)


class SupervisorAgent:
    """
    Supervisor agent that routes queries to appropriate specialized agents
    """

    def __init__(self):
        self.llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=MODEL_CONFIG["llm_model"],
            temperature=MODEL_CONFIG["temperature"],
            max_tokens=MODEL_CONFIG["max_tokens"],
        )

        # Initialize specialized agents
        self.db_agent = DatabaseAgent()
        self.rag_agent = RAGAgent()

        # Setup routing chain
        self._setup_routing_chain()

        # Build the agent graph
        self._build_agent_graph()

    def _setup_routing_chain(self):
        """Setup the query routing chain"""

        routing_prompt = PromptTemplate(
            input_variables=["query"],
            template="""
            You are a banking assistant query router. Your job is to 
            determine which type of agent should handle a user's query.
            
            Available Agents:
            1. DATABASE - Handles queries about user-specific data, 
               eligibility, transactions, account info, credit scores, 
               income verification
            2. RAG - Handles general knowledge queries about bank policies, 
               credit card benefits, FAQs, application processes, fees, rates
            
            User Query: {query}
            
            Analysis Guidelines:
            - If the query asks about "my", "I", or specific user data → DATABASE
            - If asking "What credit card am I eligible for?" → DATABASE  
            - If asking "What are my transactions?" → DATABASE
            - If asking "What is my credit score?" → DATABASE
            - If asking about general card benefits → RAG
            - If asking about bank policies → RAG
            - If asking "What are the benefits of Platinum card?" → RAG
            - If asking about fees, rates, general info → RAG
            - If asking FAQs → RAG
            
            Respond with exactly one word: DATABASE or RAG
            
            Agent:
            """,
        )

        self.routing_chain = LLMChain(llm=self.llm, prompt=routing_prompt, verbose=True)

    def route_query(self, query: str) -> str:
        """
        Route query to appropriate agent

        Args:
            query (str): User query

        Returns:
            str: Agent type (DATABASE or RAG)
        """
        try:
            result = self.routing_chain.run(query=query)
            agent_type = result.strip().upper()

            # Validate result
            if agent_type in ["DATABASE", "RAG"]:
                return agent_type
            else:
                # Default to RAG for general queries
                return "RAG"

        except Exception as e:
            print(f"Routing error: {str(e)}")
            # Default to RAG for safety
            return "RAG"

    def _build_agent_graph(self):
        """Build the LangGraph workflow"""

        # Create state graph
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("router", self._router_node)
        workflow.add_node("database_agent", self._database_node)
        workflow.add_node("rag_agent", self._rag_node)
        workflow.add_node("synthesizer", self._synthesis_node)

        # Add edges
        workflow.add_edge(START, "router")

        # Conditional routing from router
        workflow.add_conditional_edges(
            "router",
            self._route_condition,
            {"database": "database_agent", "rag": "rag_agent"},
        )

        # Both agents lead to synthesizer
        workflow.add_edge("database_agent", "synthesizer")
        workflow.add_edge("rag_agent", "synthesizer")
        workflow.add_edge("synthesizer", END)

        # Compile the graph
        self.workflow = workflow.compile()

    def _router_node(self, state: AgentState) -> AgentState:
        """Router node that determines which agent to use"""
        agent_type = self.route_query(state.query)
        state.agent_type = agent_type.lower()
        state.messages.append(f"Routing to {agent_type} agent")
        return state

    def _route_condition(self, state: AgentState) -> Literal["database", "rag"]:
        """Conditional routing function"""
        return state.agent_type

    def _database_node(self, state: AgentState) -> AgentState:
        """Database agent processing node"""
        try:
            response = self.db_agent.process_query(state.query, state.user_context)
            state.db_response = response
            state.messages.append("Database agent completed processing")
        except Exception as e:
            state.db_response = {
                "success": False,
                "error": f"Database agent error: {str(e)}",
            }
        return state

    def _rag_node(self, state: AgentState) -> AgentState:
        """RAG agent processing node"""
        try:
            response = self.rag_agent.process_query(state.query)
            state.rag_response = response
            state.messages.append("RAG agent completed processing")
        except Exception as e:
            state.rag_response = {
                "success": False,
                "error": f"RAG agent error: {str(e)}",
            }
        return state

    def _synthesis_node(self, state: AgentState) -> AgentState:
        """Synthesis node that formats the final response"""

        if state.agent_type == "database":
            response = state.db_response
        else:
            response = state.rag_response

        # Format the response
        if response.get("success", False):
            if state.agent_type == "database":
                final_response = self._format_database_response(response)
            else:
                final_response = self._format_rag_response(response)
        else:
            final_response = {
                "success": False,
                "error": response.get("error", "Unknown error occurred"),
                "answer": "I apologize, but I couldn't process your request.",
            }

        state.final_response = final_response
        state.messages.append("Response synthesis completed")
        return state

    def _format_database_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Format database agent response"""

        formatted_response = {
            "success": True,
            "agent_used": "Database Agent",
            "query_type": "User Data Query",
        }

        if "results" in response and response["results"]:
            # Format tabular data
            results = response["results"]

            if len(results) == 1:
                # Single result - format as detailed info
                result = results[0]
                if "recommended_card" in result:
                    # Eligibility response
                    formatted_response["answer"] = (
                        f"Based on your profile, you are eligible for the "
                        f"{result['recommended_card']} credit card. "
                        f"Your credit score is "
                        f"{result.get('credit_score', 'N/A')} "
                        f"and annual income is "
                        f"${result.get('income', 0):,.2f}."
                    )
                    formatted_response["user_data"] = result
                else:
                    # General query result
                    formatted_response["answer"] = self._format_single_result(result)
                    formatted_response["data"] = result
            else:
                # Multiple results
                formatted_response["answer"] = f"Found {len(results)} results:"
                formatted_response["data"] = results

        elif "eligibility_explanation" in response:
            # Eligibility explanation
            formatted_response["answer"] = response["eligibility_explanation"]
            formatted_response["user_data"] = response.get("user_data", {})

        else:
            formatted_response["answer"] = response.get(
                "message", "Query completed successfully"
            )

        formatted_response["sql_query"] = response.get("sql_query")
        return formatted_response

    def _format_rag_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Format RAG agent response"""

        return {
            "success": True,
            "agent_used": "Knowledge Base Agent",
            "query_type": "General Information Query",
            "answer": response.get("answer", "No answer available"),
            "sources": response.get("sources", []),
            "num_sources": response.get("num_sources", 0),
        }

    def _format_single_result(self, result: Dict[str, Any]) -> str:
        """Format a single database result into readable text"""

        formatted_parts = []
        for key, value in result.items():
            if key in ["id", "user_id", "doc_id", "chunk_id"]:
                continue  # Skip technical IDs

            # Format key names to be more readable
            readable_key = key.replace("_", " ").title()

            if isinstance(value, (int, float)) and "amount" in key.lower():
                formatted_parts.append(f"{readable_key}: ${value:,.2f}")
            elif isinstance(value, str) and "date" in key.lower():
                formatted_parts.append(f"{readable_key}: {value}")
            else:
                formatted_parts.append(f"{readable_key}: {value}")

        return "; ".join(formatted_parts)

    def process_query(
        self, query: str, user_context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Main method to process queries through the multi-agent system

        Args:
            query (str): User query
            user_context (Dict, optional): User context information

        Returns:
            Dict containing the processed response
        """
        try:
            # Create initial state
            initial_state = AgentState(query=query, user_context=user_context or {})

            # Run the workflow
            final_state = self.workflow.invoke(initial_state)

            # Return the final response
            response = final_state.final_response
            response["workflow_messages"] = final_state.messages
            response["agent_type"] = final_state.agent_type

            return response

        except Exception as e:
            return {
                "success": False,
                "error": f"Supervisor agent error: {str(e)}",
                "answer": (
                    "I apologize, but I encountered an error "
                    "processing your request."
                ),
            }

    def get_user_eligibility(self, user_email: str) -> Dict[str, Any]:
        """
        Get user credit card eligibility

        Args:
            user_email (str): User's email address

        Returns:
            Dict containing eligibility information
        """
        return self.db_agent.get_user_eligibility(user_email)

    def search_knowledge_base(self, query: str) -> Dict[str, Any]:
        """
        Search the knowledge base directly

        Args:
            query (str): Search query

        Returns:
            Dict containing search results
        """
        return self.rag_agent.process_query(query)

    def get_card_info(self, card_type: str) -> Dict[str, Any]:
        """
        Get information about a specific credit card

        Args:
            card_type (str): Credit card type

        Returns:
            Dict containing card information
        """
        return self.rag_agent.get_card_benefits(card_type)
