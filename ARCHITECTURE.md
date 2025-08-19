# Multi-Agent Banking Assistant - Technical Architecture

## System Overview

This project implements a sophisticated multi-agent banking assistant that leverages **LangChain**, **LangGraph**, **FastAPI**, and **Streamlit** to provide intelligent banking services through specialized AI agents.

## 🏗️ Architecture Components

### 1. Supervisor Agent (`agents/supervisor_agent.py`)
- **Purpose**: Central orchestrator that routes queries to appropriate specialist agents
- **Technology**: LangGraph StateGraph for workflow management
- **Key Features**:
  - Intelligent query classification (Database vs RAG)
  - Multi-agent state management
  - Response synthesis and formatting
  - Error handling and fallback mechanisms

### 2. Database Agent (`agents/db_agent.py`)
- **Purpose**: Handles user-specific data queries with natural language to SQL conversion
- **Key Features**:
  - **NL2SQL Translation**: Converts natural language queries to PostgreSQL
  - **SQL Validation**: Regex-based safety checks to prevent dangerous operations
  - **Read-only Enforcement**: Only SELECT statements allowed
  - **User Eligibility**: Automatic credit card recommendations based on profile
  - **Functions Exposed**:
    - `validate_sql(query)` - Ensures query safety
    - `nl_to_sql(nl_query, context)` - Natural language to SQL conversion
    - `run_sql(query)` - Safe SQL execution
    - `process_query(nl_query, context)` - Complete query processing pipeline

### 3. RAG Agent (`agents/rag_agent.py`)
- **Purpose**: Handles general knowledge queries using Retrieval-Augmented Generation
- **Key Features**:
  - **Document Processing**: Loads and chunks bank policies and FAQs
  - **Vector Store**: FAISS-based semantic search with sentence transformers
  - **Contextual Retrieval**: Top-k document retrieval with similarity scoring
  - **LLM Answering**: GPT-3.5-turbo for generating contextual responses
  - **Functions Exposed**:
    - `load_documents(path)` - Document loading and preprocessing
    - `create_embeddings(texts)` - Vector embedding generation
    - `retrieve_relevant_docs(query, k)` - Semantic document retrieval
    - `generate_answer(query, context)` - LLM-based answer generation

### 4. FastAPI Backend (`main.py`)
- **Purpose**: RESTful API layer providing access to all agents
- **Endpoints**:
  - `POST /query` - General query processing through supervisor
  - `POST /eligibility` - Direct credit card eligibility checks
  - `POST /card-info` - Credit card information lookup
  - `POST /db-query` - Direct database agent queries
  - `POST /rag-query` - Direct RAG agent queries
  - `GET /health` - System health check
  - `GET /system-status` - Detailed agent status
  - `GET /sample-queries` - Example queries for testing

### 5. Streamlit Frontend (`streamlit_app.py`)
- **Purpose**: User-friendly web interface for interacting with the banking assistant
- **Features**:
  - Multiple interaction modes (General Assistant, Eligibility Check, etc.)
  - Real-time API status monitoring
  - Formatted response display with data tables
  - Sample user selection for testing
  - Query examples and documentation

## 📊 Data Architecture

### Database Schema (`database/schema.sql`)

#### Core Tables:
- **users**: User profiles with credit scores, income, employment status
- **transactions**: Transaction history and spending patterns
- **credit_cards**: Active credit cards and limits

#### Computed Views:
- **user_eligibility**: Pre-computed view combining user data with card recommendations

#### Sample Data:
- 10 realistic user profiles with varying financial backgrounds
- Transaction history spanning different categories
- Existing credit card assignments

### Vector Store
- **Technology**: FAISS IndexFlatL2 for L2 distance similarity
- **Embeddings**: sentence-transformers 'all-MiniLM-L6-v2' (384 dimensions)
- **Chunking Strategy**: 1000 characters with 200 character overlap
- **Content**: Comprehensive bank policies, card benefits, FAQs

## 🔄 Workflow Patterns

### 1. Query Routing Flow
```python
User Query → Supervisor Agent → Query Classification → Agent Selection → Processing → Response Synthesis
```

### 2. Database Agent Flow
```python
NL Query → Schema Context → LLM Translation → SQL Validation → Safe Execution → Result Formatting
```

### 3. RAG Agent Flow
```python
User Query → Embedding Generation → Vector Search → Document Retrieval → Context Assembly → LLM Generation
```

## 🔐 Security Implementation

### SQL Injection Prevention
- **Validation Layer**: Multi-stage SQL query validation
- **Dangerous Keywords**: Blocked operations (INSERT, UPDATE, DELETE, DROP, etc.)
- **Read-only Enforcement**: Only SELECT statements permitted
- **Parameterized Execution**: Safe query execution via pandas

### API Security
- **CORS Configuration**: Controlled cross-origin access
- **Input Validation**: Pydantic models for request/response validation
- **Error Handling**: Sanitized error messages without data leakage

## 🎯 Credit Card Eligibility Logic

### Eligibility Matrix
| Card Type | Min Credit Score | Min Annual Income | Features |
|-----------|------------------|-------------------|----------|
| Classic   | 650              | $25,000           | 1% cashback, no annual fee |
| Gold      | 700              | $50,000           | 2% on groceries/gas |
| Platinum  | 750              | $75,000           | 3% on travel/dining, lounge access |
| Elite     | 780              | $100,000          | 4% on travel, unlimited benefits |

### Implementation
- **Database View**: Pre-computed recommendations in `user_eligibility`
- **Business Logic**: SQL CASE statements for real-time classification
- **Explanation Generation**: Detailed eligibility reasoning

## 🚀 Performance Optimizations

### Database Performance
- **Indexes**: Strategic indexes on credit_score, income, employment_status
- **Views**: Pre-computed user_eligibility for faster queries
- **Connection Management**: Efficient database connection handling

### Vector Store Performance
- **Embedding Caching**: Reuse of computed embeddings
- **Chunking Strategy**: Optimized for retrieval accuracy vs performance
- **Index Type**: FAISS L2 for efficient similarity computation

### API Performance
- **Singleton Pattern**: Reuse of agent instances
- **Async Operations**: FastAPI async/await for concurrent requests
- **Response Caching**: Strategic caching opportunities

## 🔧 Configuration Management

### Environment Variables (`config.py`)
- **Database Configuration**: PostgreSQL connection parameters
- **OpenAI Configuration**: API keys and model settings
- **Vector Store Configuration**: Chunking and retrieval parameters
- **API Configuration**: Server host, port, and debug settings

### Model Configuration
- **LLM**: GPT-3.5-turbo with temperature 0.1 for consistency
- **Embeddings**: text-embedding-3-large for high-quality vectors
- **Max Tokens**: 2000 for comprehensive responses

## 🧪 Testing Strategy

### Sample Data
- **Realistic Profiles**: 10 users with diverse financial backgrounds
- **Transaction History**: Representative spending patterns
- **Edge Cases**: Users at eligibility boundaries

### Query Examples
- **Database Queries**: User-specific eligibility and transaction queries
- **RAG Queries**: General banking knowledge and policy questions
- **Mixed Scenarios**: Complex queries requiring both agents

## 📈 Monitoring and Observability

### System Status Endpoints
- **Agent Health**: Individual agent status monitoring
- **Vector Store Status**: Document loading and indexing status
- **Database Connectivity**: PostgreSQL connection verification

### Logging and Debugging
- **Verbose Chains**: LangChain verbose mode for debugging
- **Error Tracking**: Comprehensive error handling and logging
- **Performance Metrics**: Query processing times and success rates

## 🔮 Extension Points

### Additional Agents
- **Fraud Detection Agent**: Transaction anomaly detection
- **Investment Advisory Agent**: Portfolio recommendations
- **Customer Service Agent**: Support ticket handling

### Enhanced Features
- **Multi-language Support**: Internationalization capabilities
- **Voice Interface**: Speech-to-text integration
- **Mobile App**: React Native or Flutter frontend

### Advanced Analytics
- **User Behavior Analysis**: Spending pattern insights
- **Predictive Modeling**: Credit risk assessment
- **Real-time Recommendations**: Dynamic product suggestions

This architecture provides a robust, scalable foundation for intelligent banking services while maintaining security, performance, and extensibility. 