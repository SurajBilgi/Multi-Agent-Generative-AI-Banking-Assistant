"""
FastAPI application for Multi-Agent Banking Assistant
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
import uvicorn
import os
from agents.supervisor_agent import SupervisorAgent
from config import API_CONFIG

# Initialize FastAPI app
app = FastAPI(
    title="Multi-Agent Banking Assistant",
    description="A comprehensive banking assistant using LangChain + LangGraph",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize supervisor agent (singleton)
supervisor_agent = None


def get_supervisor_agent() -> SupervisorAgent:
    """Dependency to get supervisor agent instance"""
    global supervisor_agent
    if supervisor_agent is None:
        supervisor_agent = SupervisorAgent()
    return supervisor_agent


# Pydantic models for API requests/responses
class QueryRequest(BaseModel):
    """Request model for general queries"""

    query: str = Field(..., description="User query")
    user_email: Optional[str] = Field(None, description="User email for context")


class DataEntryRequest(BaseModel):
    """Request model for data entry operations"""

    operation: str = Field(
        ..., description="Operation type: insert_user, update_user, insert_transaction"
    )
    data: Dict[str, Any] = Field(..., description="Data for the operation")


class EligibilityRequest(BaseModel):
    """Request model for eligibility queries"""

    user_email: str = Field(..., description="User email address")


class CardInfoRequest(BaseModel):
    """Request model for card information"""

    card_type: str = Field(..., description="Credit card type")


class QueryResponse(BaseModel):
    """Response model for queries"""

    success: bool
    answer: str
    agent_used: Optional[str] = None
    query_type: Optional[str] = None
    sources: Optional[List[str]] = None
    user_data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# API Routes


@app.get("/", response_class=HTMLResponse)
async def home():
    """Home page with basic information"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Multi-Agent Banking Assistant</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 800px; margin: 0 auto; }
            .endpoint { background: #f5f5f5; padding: 15px; margin: 10px 0; border-radius: 5px; }
            .method { color: #007bff; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Multi-Agent Banking Assistant API</h1>
            <p>A comprehensive banking assistant using LangChain + LangGraph + FastAPI</p>
            
            <h2>Available Endpoints:</h2>
            
            <div class="endpoint">
                <span class="method">POST</span> <strong>/query</strong>
                <p>General query processing through supervisor agent</p>
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <strong>/eligibility</strong>
                <p>Get credit card eligibility for a specific user</p>
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <strong>/card-info</strong>
                <p>Get information about specific credit card types</p>
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <strong>/db-query</strong>
                <p>Direct database query processing</p>
            </div>
            
            <div class="endpoint">
                <span class="method">POST</span> <strong>/rag-query</strong>
                <p>Direct knowledge base query processing</p>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <strong>/health</strong>
                <p>Health check endpoint</p>
            </div>
            
            <h3>Interactive API Documentation:</h3>
            <p><a href="/docs">Swagger UI Documentation</a></p>
            <p><a href="/redoc">ReDoc Documentation</a></p>
        </div>
    </body>
    </html>
    """


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Multi-Agent Banking Assistant"}


@app.post("/query", response_model=QueryResponse)
async def process_query(
    request: QueryRequest, supervisor: SupervisorAgent = Depends(get_supervisor_agent)
):
    """
    Process general queries through the supervisor agent

    The supervisor agent will automatically route the query to either:
    - Database Agent: for user-specific queries (eligibility, transactions, etc.)
    - RAG Agent: for general knowledge queries (policies, benefits, etc.)
    """
    try:
        # Prepare user context
        user_context = {}
        if request.user_email:
            user_context["email"] = request.user_email

        # Process query
        result = supervisor.process_query(request.query, user_context)

        return QueryResponse(
            success=result.get("success", False),
            answer=result.get("answer", "No answer available"),
            agent_used=result.get("agent_used"),
            query_type=result.get("query_type"),
            sources=result.get("sources"),
            user_data=result.get("user_data"),
            error=result.get("error"),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}",
        )


@app.post("/eligibility", response_model=QueryResponse)
async def get_user_eligibility(
    request: EligibilityRequest,
    supervisor: SupervisorAgent = Depends(get_supervisor_agent),
):
    """
    Get credit card eligibility for a specific user

    This endpoint directly calls the database agent to retrieve
    user eligibility information based on their profile.
    """
    try:
        result = supervisor.get_user_eligibility(request.user_email)

        if result.get("success", False):
            return QueryResponse(
                success=True,
                answer=result.get(
                    "eligibility_explanation", "Eligibility check completed"
                ),
                agent_used="Database Agent",
                query_type="Eligibility Check",
                user_data=result.get("user_data"),
            )
        else:
            return QueryResponse(
                success=False,
                answer="User not found or eligibility check failed",
                error=result.get("error", "Unknown error"),
            )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error checking eligibility: {str(e)}",
        )


@app.post("/card-info", response_model=QueryResponse)
async def get_card_information(
    request: CardInfoRequest,
    supervisor: SupervisorAgent = Depends(get_supervisor_agent),
):
    """
    Get detailed information about a specific credit card type

    This endpoint queries the knowledge base for comprehensive
    information about card benefits, features, and requirements.
    """
    try:
        result = supervisor.get_card_info(request.card_type)

        return QueryResponse(
            success=result.get("success", False),
            answer=result.get("answer", "No information available"),
            agent_used="Knowledge Base Agent",
            query_type="Card Information",
            sources=result.get("sources"),
            error=result.get("error"),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting card information: {str(e)}",
        )


@app.post("/db-query", response_model=QueryResponse)
async def direct_database_query(
    request: QueryRequest, supervisor: SupervisorAgent = Depends(get_supervisor_agent)
):
    """
    Direct database query processing

    This endpoint bypasses the supervisor and directly queries
    the database agent for user-specific information.
    """
    try:
        # Prepare user context
        user_context = {}
        if request.user_email:
            user_context["email"] = request.user_email

        # Direct database query
        result = supervisor.db_agent.process_query(request.query, user_context)

        response_data = {
            "success": result.get("success", False),
            "answer": "",
            "agent_used": "Database Agent",
            "query_type": "Direct Database Query",
        }

        if result.get("success", False):
            if result.get("results"):
                response_data["answer"] = f"Found {len(result['results'])} result(s)"
                response_data["user_data"] = {"results": result["results"]}
            else:
                response_data["answer"] = result.get("message", "Query completed")
        else:
            response_data["answer"] = "Database query failed"
            response_data["error"] = result.get("error")

        return QueryResponse(**response_data)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing database query: {str(e)}",
        )


@app.post("/rag-query", response_model=QueryResponse)
async def direct_rag_query(
    request: QueryRequest, supervisor: SupervisorAgent = Depends(get_supervisor_agent)
):
    """
    Direct RAG (knowledge base) query processing

    This endpoint bypasses the supervisor and directly queries
    the RAG agent for general banking information.
    """
    try:
        result = supervisor.rag_agent.process_query(request.query)

        return QueryResponse(
            success=result.get("success", False),
            answer=result.get("answer", "No answer available"),
            agent_used="Knowledge Base Agent",
            query_type="Direct RAG Query",
            sources=result.get("sources"),
            error=result.get("error"),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing RAG query: {str(e)}",
        )


# Additional utility endpoints


@app.get("/sample-queries")
async def get_sample_queries():
    """Get sample queries for testing the system"""
    return {
        "database_queries": [
            "What credit card am I eligible for?",
            "Show me my recent transactions",
            "What is my credit score?",
            "What are my account details?",
            "Am I eligible for a Platinum card?",
        ],
        "rag_queries": [
            "What are the benefits of the Platinum credit card?",
            "What are the interest rates for different cards?",
            "How do I apply for a credit card?",
            "What documents are required for application?",
            "What are the foreign transaction fees?",
            "How long does approval take?",
            "What are the annual fees for each card?",
        ],
        "sample_users": [
            "john.doe@email.com",
            "jane.smith@email.com",
            "sarah.wilson@email.com",
            "chris.lee@email.com",
        ],
    }


@app.get("/system-status")
async def get_system_status():
    """Get system status and agent information"""
    try:
        supervisor = get_supervisor_agent()

        return {
            "status": "operational",
            "agents": {
                "supervisor": "active",
                "database_agent": "active" if supervisor.db_agent else "inactive",
                "rag_agent": "active" if supervisor.rag_agent else "inactive",
            },
            "vector_store": {
                "documents_loaded": (
                    len(supervisor.rag_agent.documents)
                    if supervisor.rag_agent.documents
                    else 0
                ),
                "chunks_created": (
                    len(supervisor.rag_agent.document_chunks)
                    if supervisor.rag_agent.document_chunks
                    else 0
                ),
                "vector_store_ready": supervisor.rag_agent.vector_store is not None,
            },
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


@app.post("/data-management")
async def secure_data_management(request: DataEntryRequest):
    """
    Secure data management endpoint for controlled INSERT/UPDATE operations
    Used by the data entry interface to add/update customers and transactions
    """
    try:
        import psycopg2
        from config import DATABASE_CONFIG

        # Establish database connection
        conn = psycopg2.connect(
            host=DATABASE_CONFIG["host"],
            port=DATABASE_CONFIG["port"],
            database=DATABASE_CONFIG["database"],
            user=DATABASE_CONFIG["user"],
            password=DATABASE_CONFIG["password"],
        )
        cursor = conn.cursor()

        if request.operation == "insert_user":
            # Validate required fields
            required_fields = [
                "name",
                "email",
                "credit_score",
                "income",
                "employment_status",
            ]
            for field in required_fields:
                if field not in request.data:
                    raise ValueError(f"Missing required field: {field}")

            # Check if email already exists
            cursor.execute(
                "SELECT COUNT(*) FROM users WHERE email = %s", (request.data["email"],)
            )
            if cursor.fetchone()[0] > 0:
                return {"success": False, "error": "Email already exists"}

            # Insert new user
            cursor.execute(
                """
                INSERT INTO users (name, email, credit_score, income, employment_status, 
                                 employment_length_months, spending_pattern) 
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
                (
                    request.data["name"],
                    request.data["email"],
                    request.data["credit_score"],
                    request.data["income"],
                    request.data["employment_status"],
                    request.data.get("employment_length_months", 0),
                    request.data.get("spending_pattern", "moderate"),
                ),
            )

        elif request.operation == "update_user":
            # Validate email exists
            if "email" not in request.data:
                raise ValueError("Email is required for user updates")

            cursor.execute(
                "SELECT COUNT(*) FROM users WHERE email = %s", (request.data["email"],)
            )
            if cursor.fetchone()[0] == 0:
                return {"success": False, "error": "User not found"}

            # Build dynamic update query
            update_fields = []
            update_values = []

            allowed_fields = [
                "name",
                "credit_score",
                "income",
                "employment_status",
                "employment_length_months",
                "spending_pattern",
            ]

            for field in allowed_fields:
                if field in request.data and field != "email":
                    update_fields.append(f"{field} = %s")
                    update_values.append(request.data[field])

            if update_fields:
                update_fields.append("last_updated = CURRENT_TIMESTAMP")
                update_values.append(request.data["email"])

                query = f"UPDATE users SET {', '.join(update_fields)} WHERE email = %s"
                cursor.execute(query, update_values)

        elif request.operation == "insert_transaction":
            # Validate required fields
            required_fields = ["user_email", "amount", "category"]
            for field in required_fields:
                if field not in request.data:
                    raise ValueError(f"Missing required field: {field}")

            # Get user ID
            cursor.execute(
                "SELECT id FROM users WHERE email = %s", (request.data["user_email"],)
            )
            user_result = cursor.fetchone()
            if not user_result:
                return {"success": False, "error": "User not found"}

            user_id = user_result[0]

            # Insert transaction
            cursor.execute(
                """
                INSERT INTO transactions (user_id, amount, category, description, transaction_date) 
                VALUES (%s, %s, %s, %s, %s)
            """,
                (
                    user_id,
                    request.data["amount"],
                    request.data["category"],
                    request.data.get("description", ""),
                    (
                        request.data.get("transaction_date")
                        if request.data.get("transaction_date") != "CURRENT_TIMESTAMP"
                        else None
                    ),
                ),
            )

        else:
            return {
                "success": False,
                "error": f"Unsupported operation: {request.operation}",
            }

        # Commit the transaction
        conn.commit()
        cursor.close()
        conn.close()

        return {
            "success": True,
            "message": f"Operation {request.operation} completed successfully",
        }

    except ValueError as e:
        return {"success": False, "error": str(e)}
    except psycopg2.Error as e:
        return {"success": False, "error": f"Database error: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": f"Unexpected error: {str(e)}"}


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return {
        "error": "Endpoint not found",
        "detail": "The requested endpoint does not exist",
    }


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return {"error": "Internal server error", "detail": "An unexpected error occurred"}


# Main execution
if __name__ == "__main__":
    # Check if required environment variables are set
    if not os.getenv("OPENAI_API_KEY"):
        print("Warning: OPENAI_API_KEY environment variable not set")

    print("Starting Multi-Agent Banking Assistant API...")
    print(f"API Documentation available at: http://localhost:{API_CONFIG['port']}/docs")
    print(f"Alternative documentation at: http://localhost:{API_CONFIG['port']}/redoc")

    uvicorn.run(
        "main:app",
        host=API_CONFIG["host"],
        port=API_CONFIG["port"],
        reload=API_CONFIG["debug"],
        log_level="info",
    )
