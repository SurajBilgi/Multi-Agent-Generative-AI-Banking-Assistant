"""
Pydantic Models for FastAPI Banking Assistant API

Comprehensive request/response models with validation,
documentation, and type safety for all API endpoints.
"""

from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, EmailStr, validator, root_validator
from pydantic.types import PositiveFloat, PositiveInt


class CardType(str, Enum):
    """Credit card types"""

    CLASSIC = "Classic"
    GOLD = "Gold"
    PLATINUM = "Platinum"
    ELITE = "Elite"


class EmploymentStatus(str, Enum):
    """Employment status options"""

    FULL_TIME = "full-time"
    PART_TIME = "part-time"
    SELF_EMPLOYED = "self-employed"
    UNEMPLOYED = "unemployed"
    RETIRED = "retired"
    CONTRACT = "contract"


class SpendingPattern(str, Enum):
    """Spending pattern categories"""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class TransactionCategory(str, Enum):
    """Transaction categories"""

    GROCERIES = "groceries"
    DINING = "dining"
    TRAVEL = "travel"
    GAS = "gas"
    ENTERTAINMENT = "entertainment"
    SHOPPING = "shopping"
    UTILITIES = "utilities"
    COFFEE = "coffee"
    BUSINESS = "business"
    OTHER = "other"


class DataOperation(str, Enum):
    """Data management operations"""

    INSERT_USER = "insert_user"
    UPDATE_USER = "update_user"
    INSERT_TRANSACTION = "insert_transaction"
    DELETE_USER = "delete_user"


# Request Models
class QueryRequest(BaseModel):
    """Main query request model"""

    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Natural language query for the banking assistant",
        example="What credit card am I eligible for?",
    )
    user_email: Optional[EmailStr] = Field(
        None,
        description="User's email for personalized responses",
        example="john.doe@email.com",
    )
    include_context: bool = Field(
        True, description="Whether to include contextual information in response"
    )

    class Config:
        schema_extra = {
            "example": {
                "query": "What credit card am I eligible for?",
                "user_email": "john.doe@email.com",
                "include_context": True,
            }
        }


class EligibilityRequest(BaseModel):
    """Credit card eligibility request"""

    user_email: EmailStr = Field(
        ...,
        description="User's email address for eligibility check",
        example="john.doe@email.com",
    )
    card_type: Optional[CardType] = Field(
        None, description="Specific card type to check eligibility for"
    )

    class Config:
        schema_extra = {
            "example": {"user_email": "john.doe@email.com", "card_type": "Platinum"}
        }


class DatabaseQueryRequest(BaseModel):
    """Database query request"""

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="SQL query or natural language database query",
        example="SELECT * FROM users WHERE credit_score > 750",
    )
    user_email: Optional[EmailStr] = Field(
        None, description="User context for personalized queries"
    )
    is_direct_sql: bool = Field(
        False, description="Whether this is a direct SQL query or natural language"
    )
    limit: Optional[int] = Field(
        100, ge=1, le=1000, description="Maximum number of results to return"
    )

    @validator("query")
    def validate_query(cls, v):
        # Basic SQL injection prevention
        dangerous_keywords = [
            "DROP",
            "DELETE",
            "INSERT",
            "UPDATE",
            "ALTER",
            "CREATE",
            "TRUNCATE",
        ]
        query_upper = v.upper()
        for keyword in dangerous_keywords:
            if keyword in query_upper and not query_upper.strip().startswith("SELECT"):
                raise ValueError(f"Dangerous SQL operation detected: {keyword}")
        return v


class RAGQueryRequest(BaseModel):
    """RAG (Knowledge base) query request"""

    query: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Query for the knowledge base",
        example="What are the benefits of the Platinum credit card?",
    )
    top_k: int = Field(
        5, ge=1, le=20, description="Number of relevant documents to retrieve"
    )

    class Config:
        schema_extra = {
            "example": {
                "query": "What are the benefits of the Platinum credit card?",
                "top_k": 5,
            }
        }


class CardInfoRequest(BaseModel):
    """Credit card information request"""

    card_type: CardType = Field(
        ..., description="Type of credit card to get information about"
    )
    include_requirements: bool = Field(
        True, description="Whether to include eligibility requirements"
    )
    include_fees: bool = Field(True, description="Whether to include fee information")


class DataManagementRequest(BaseModel):
    """Data management request"""

    operation: DataOperation = Field(
        ..., description="Type of data operation to perform"
    )
    data: Dict[str, Any] = Field(..., description="Data for the operation")

    @root_validator
    def validate_operation_data(cls, values):
        operation = values.get("operation")
        data = values.get("data", {})

        if operation == DataOperation.INSERT_USER:
            required_fields = ["name", "email", "credit_score", "income"]
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"Missing required field for insert_user: {field}")

        elif operation == DataOperation.UPDATE_USER:
            if "email" not in data:
                raise ValueError("Email required for update_user operation")

        elif operation == DataOperation.INSERT_TRANSACTION:
            required_fields = ["user_email", "amount", "category"]
            for field in required_fields:
                if field not in data:
                    raise ValueError(
                        f"Missing required field for insert_transaction: {field}"
                    )

        return values


class BatchQueryRequest(BaseModel):
    """Batch query request for multiple queries"""

    queries: List[QueryRequest] = Field(
        ..., min_items=1, max_items=10, description="List of queries to process"
    )
    parallel_processing: bool = Field(
        True, description="Whether to process queries in parallel"
    )


# Response Models
class UserData(BaseModel):
    """User data model"""

    id: Optional[int] = None
    name: str
    email: EmailStr
    credit_score: int = Field(ge=300, le=850)
    income: PositiveFloat
    employment_status: EmploymentStatus
    employment_length_months: int = Field(ge=0)
    spending_pattern: SpendingPattern
    recommended_card: Optional[str] = None
    total_spending: Optional[float] = None
    transaction_count: Optional[int] = None


class QueryResponse(BaseModel):
    """Main query response model"""

    success: bool
    answer: str
    agent_used: Optional[str] = None
    query_type: Optional[str] = None
    user_data: Optional[Dict[str, Any]] = None
    sources: Optional[List[str]] = None
    sql_query: Optional[str] = None
    processing_time: Optional[float] = None
    error: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "answer": "Based on your profile, you are eligible for the Platinum credit card.",
                "agent_used": "Database Agent",
                "query_type": "User Data Query",
                "user_data": {
                    "name": "John Doe",
                    "credit_score": 780,
                    "recommended_card": "Platinum",
                },
                "processing_time": 0.45,
            }
        }


class EligibilityResponse(BaseModel):
    """Credit card eligibility response"""

    success: bool
    user_data: Optional[UserData] = None
    eligibility_explanation: Optional[str] = None
    recommended_card: Optional[str] = None
    alternative_cards: Optional[List[str]] = None
    requirements_met: Optional[Dict[str, bool]] = None
    error: Optional[str] = None


class DatabaseQueryResponse(BaseModel):
    """Database query response"""

    success: bool
    results: Optional[List[Dict[str, Any]]] = None
    count: Optional[int] = None
    columns: Optional[List[str]] = None
    sql_query: Optional[str] = None
    execution_time: Optional[float] = None
    error: Optional[str] = None


class RAGQueryResponse(BaseModel):
    """RAG query response"""

    success: bool
    answer: Optional[str] = None
    sources: Optional[List[str]] = None
    num_sources: Optional[int] = None
    confidence_score: Optional[float] = None
    error: Optional[str] = None


class CardInfoResponse(BaseModel):
    """Credit card information response"""

    success: bool
    card_type: Optional[str] = None
    benefits: Optional[List[str]] = None
    requirements: Optional[Dict[str, Any]] = None
    fees: Optional[Dict[str, float]] = None
    credit_limit_range: Optional[str] = None
    interest_rate: Optional[str] = None
    error: Optional[str] = None


class DataManagementResponse(BaseModel):
    """Data management response"""

    success: bool
    message: Optional[str] = None
    affected_rows: Optional[int] = None
    created_id: Optional[int] = None
    error: Optional[str] = None


class BatchQueryResponse(BaseModel):
    """Batch query response"""

    success: bool
    results: List[Dict[str, Any]]
    total_queries: int
    successful_queries: Optional[int] = None
    failed_queries: Optional[int] = None
    processing_time: Optional[float] = None
    error: Optional[str] = None


# System Models
class AgentStatus(BaseModel):
    """Individual agent status"""

    name: str
    status: str  # active, inactive, error
    last_used: Optional[datetime] = None
    total_queries: Optional[int] = None
    error_count: Optional[int] = None


class DatabaseStatus(BaseModel):
    """Database status"""

    connected: bool
    connection_pool_size: Optional[int] = None
    active_connections: Optional[int] = None
    query_count: Optional[int] = None
    avg_query_time: Optional[float] = None


class CacheStatus(BaseModel):
    """Cache status"""

    connected: bool
    hit_rate: Optional[float] = None
    total_keys: Optional[int] = None
    memory_usage: Optional[str] = None


class VectorStoreStatus(BaseModel):
    """Vector store status"""

    documents_loaded: int
    chunks_created: int
    vector_store_ready: bool
    index_size: Optional[int] = None


class SystemStatusResponse(BaseModel):
    """System status response"""

    status: str  # operational, degraded, error
    timestamp: float
    agents: Dict[str, str]
    database: DatabaseStatus
    cache: CacheStatus
    vector_store: VectorStoreStatus
    uptime: Optional[float] = None
    version: Optional[str] = None


class MetricsData(BaseModel):
    """API metrics data"""

    total_requests: int
    requests_per_endpoint: Dict[str, int]
    avg_response_time: float
    error_rate: float
    cache_hit_rate: float
    active_connections: int


class MetricsResponse(BaseModel):
    """Metrics response"""

    success: bool
    metrics: Optional[MetricsData] = None
    time_range: Optional[str] = None
    error: Optional[str] = None


# Health Check Models
class HealthCheckResponse(BaseModel):
    """Basic health check response"""

    status: str
    timestamp: float
    version: Optional[str] = None


# Error Models
class ErrorDetail(BaseModel):
    """Error detail model"""

    code: str
    message: str
    details: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Standard error response"""

    success: bool = False
    error: str
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    timestamp: float


# Validation Models
class ValidationError(BaseModel):
    """Validation error model"""

    field: str
    message: str
    invalid_value: Any


class ValidationErrorResponse(BaseModel):
    """Validation error response"""

    success: bool = False
    error: str = "Validation Error"
    validation_errors: List[ValidationError]
    timestamp: float


# User Management Models (for future expansion)
class CreateUserRequest(BaseModel):
    """Create user request"""

    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    credit_score: int = Field(ge=300, le=850)
    income: PositiveFloat
    employment_status: EmploymentStatus
    employment_length_months: int = Field(ge=0)
    spending_pattern: SpendingPattern = SpendingPattern.MODERATE


class UpdateUserRequest(BaseModel):
    """Update user request"""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    credit_score: Optional[int] = Field(None, ge=300, le=850)
    income: Optional[PositiveFloat] = None
    employment_status: Optional[EmploymentStatus] = None
    employment_length_months: Optional[int] = Field(None, ge=0)
    spending_pattern: Optional[SpendingPattern] = None


class TransactionRequest(BaseModel):
    """Transaction creation request"""

    user_email: EmailStr
    amount: PositiveFloat
    category: TransactionCategory
    description: Optional[str] = Field(None, max_length=500)
    transaction_date: Optional[datetime] = None


class TransactionResponse(BaseModel):
    """Transaction response"""

    id: int
    user_id: int
    amount: float
    category: str
    transaction_date: datetime
    description: Optional[str] = None


# Analytics Models (for future expansion)
class AnalyticsRequest(BaseModel):
    """Analytics request"""

    metric: str
    time_range: str
    filters: Optional[Dict[str, Any]] = None


class AnalyticsResponse(BaseModel):
    """Analytics response"""

    success: bool
    data: Optional[Dict[str, Any]] = None
    chart_data: Optional[List[Dict[str, Any]]] = None
    summary: Optional[Dict[str, float]] = None
    error: Optional[str] = None
