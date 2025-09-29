# Multi-Agent Banking Assistant

A sophisticated banking assistant built with **LangChain + LangGraph + FastAPI** that uses multiple specialized AI agents to handle different types of queries.

## 🏗️ Architecture Overview

### System Components

1. **Supervisor Agent** - Routes queries to appropriate specialists using LangGraph
2. **Database Agent** - Handles user-specific queries (eligibility, transactions, account info)
3. **RAG Agent** - Processes general knowledge queries (policies, benefits, FAQs)
4. **FastAPI Backend** - RESTful API with comprehensive endpoints
5. **Streamlit Frontend** - User-friendly web interface

### 🔄 Main Workflow Architecture

```mermaid
graph TB
    Start([START]) --> Router{Router Node<br/>Query Analysis}
    
    Router -->|"Query contains 'my', 'I',<br/>user-specific data"| DBRoute["Route: DATABASE"]
    Router -->|"General policies,<br/>benefits, FAQs"| RAGRoute["Route: RAG"]
    
    DBRoute --> DatabaseAgent["🗄️ Database Agent<br/>- User eligibility<br/>- Transaction data<br/>- Credit scores<br/>- Account info"]
    
    RAGRoute --> RAGAgent["📚 RAG Agent<br/>- Card benefits<br/>- Bank policies<br/>- General FAQs<br/>- Application process"]
    
    DatabaseAgent --> Synthesizer["🔄 Synthesizer Node<br/>Format Response"]
    RAGAgent --> Synthesizer
    
    Synthesizer --> FormatDB{Agent Type?}
    FormatDB -->|DATABASE| DBFormatter["📊 Database Response<br/>- Format user data<br/>- Eligibility explanation<br/>- Tabular results"]
    FormatDB -->|RAG| RAGFormatter["📖 RAG Response<br/>- Knowledge answer<br/>- Source references<br/>- General info"]
    
    DBFormatter --> FinalResponse["✅ Final Response<br/>- Success status<br/>- Formatted answer<br/>- Agent metadata<br/>- User data/sources"]
    RAGFormatter --> FinalResponse
    
    FinalResponse --> End([END])
    
    %% Styling
    classDef startEnd fill:#e1f5fe,stroke:#0277bd,stroke-width:2px
    classDef agent fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    classDef router fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    classDef process fill:#e8f5e8,stroke:#388e3c,stroke-width:2px
    
    class Start,End startEnd
    class DatabaseAgent,RAGAgent agent
    class Router,FormatDB router
    class Synthesizer,DBFormatter,RAGFormatter,FinalResponse process
```

### 🧠 Internal Processing Flow

```mermaid
graph TD
    subgraph "AgentState Object"
        A1["query: str<br/>agent_type: str<br/>user_context: Dict<br/>db_response: Dict<br/>rag_response: Dict<br/>final_response: Dict<br/>messages: List"]
    end
    
    subgraph "Routing Logic"
        B1["LLM Routing Chain<br/>Prompt Template"]
        B2["Query Analysis:<br/>• 'my', 'I' → DATABASE<br/>• 'eligibility' → DATABASE<br/>• 'transactions' → DATABASE<br/>• 'benefits' → RAG<br/>• 'policies' → RAG"]
    end
    
    subgraph "Database Agent Flow"
        C1["Natural Language<br/>to SQL Conversion"]
        C2["SQL Validation<br/>(Security Check)"]
        C3["PostgreSQL<br/>Query Execution"]
        C4["Result Formatting<br/>& Eligibility Analysis"]
    end
    
    subgraph "RAG Agent Flow"
        D1["Vector Store<br/>Similarity Search"]
        D2["Document Retrieval<br/>(Top-K Results)"]
        D3["LLM Answer<br/>Generation"]
        D4["Source Citation<br/>& Metadata"]
    end
    
    subgraph "Response Synthesis"
        E1["Response Type<br/>Detection"]
        E2["Format Database<br/>Response"]
        E3["Format RAG<br/>Response"]
        E4["Final Response<br/>Assembly"]
    end
    
    A1 --> B1
    B1 --> B2
    B2 -->|DATABASE| C1
    B2 -->|RAG| D1
    
    C1 --> C2
    C2 --> C3
    C3 --> C4
    C4 --> E1
    
    D1 --> D2
    D2 --> D3
    D3 --> D4
    D4 --> E1
    
    E1 --> E2
    E1 --> E3
    E2 --> E4
    E3 --> E4
    
    %% Styling
    classDef state fill:#e3f2fd,stroke:#1976d2,stroke-width:2px
    classDef routing fill:#fff8e1,stroke:#f57c00,stroke-width:2px
    classDef database fill:#e8f5e8,stroke:#388e3c,stroke-width:2px
    classDef rag fill:#fce4ec,stroke:#c2185b,stroke-width:2px
    classDef synthesis fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    
    class A1 state
    class B1,B2 routing
    class C1,C2,C3,C4 database
    class D1,D2,D3,D4 rag
    class E1,E2,E3,E4 synthesis
```

### 📋 Execution Sequence

```mermaid
sequenceDiagram
    participant User
    participant Supervisor as Supervisor Agent
    participant Router as Router Node
    participant LLM as OpenAI LLM
    participant DB as Database Agent
    participant RAG as RAG Agent
    participant Synth as Synthesizer
    
    User->>Supervisor: process_query("What credit card am I eligible for?")
    
    Supervisor->>Router: Create AgentState(query, user_context)
    Router->>LLM: Route query with prompt template
    LLM-->>Router: "DATABASE"
    Router->>Supervisor: agent_type = "database"
    
    Supervisor->>DB: process_query(query, user_context)
    DB->>LLM: Convert NL to SQL
    LLM-->>DB: "SELECT ... FROM user_eligibility WHERE email = ..."
    DB->>DB: Validate SQL (security check)
    DB->>DB: Execute PostgreSQL query
    DB-->>Supervisor: {success: true, results: [...], eligibility_explanation: "..."}
    
    Supervisor->>Synth: _synthesis_node(state)
    Synth->>Synth: _format_database_response()
    Synth-->>Supervisor: final_response with formatted data
    
    Supervisor-->>User: {success: true, answer: "Based on your profile...", agent_used: "Database Agent", user_data: {...}}
    
    Note over User,Synth: Alternative flow for RAG queries
    
    User->>Supervisor: process_query("What are Platinum card benefits?")
    Router->>LLM: Route query
    LLM-->>Router: "RAG"
    
    Supervisor->>RAG: process_query(query)
    RAG->>RAG: Vector similarity search
    RAG->>RAG: Retrieve relevant documents
    RAG->>LLM: Generate answer with context
    LLM-->>RAG: Generated answer with sources
    RAG-->>Supervisor: {success: true, answer: "...", sources: [...]}
    
    Synth->>Synth: _format_rag_response()
    Supervisor-->>User: {success: true, answer: "...", agent_used: "Knowledge Base Agent", sources: [...]}
```

### 🎯 Key Architectural Features

#### **Smart Query Routing**
The Supervisor Agent uses an LLM-powered routing system to analyze queries and determine the appropriate specialist:

- **Personal Queries**: Contains pronouns ("my", "I") → Database Agent
- **Eligibility Questions**: Credit card qualification → Database Agent  
- **Transaction Queries**: Account history and spending → Database Agent
- **General Information**: Card benefits, policies, FAQs → RAG Agent
- **Product Details**: Features, rates, applications → RAG Agent

#### **State Management with LangGraph**
The system maintains a comprehensive `AgentState` object throughout the workflow:

```python
class AgentState(BaseModel):
    query: str              # Original user query
    agent_type: str         # Routed agent ("database" or "rag")
    user_context: Dict      # User email and context
    db_response: Dict       # Database agent results
    rag_response: Dict      # RAG agent results  
    final_response: Dict    # Formatted final response
    messages: List[str]     # Workflow execution log
```

#### **Security & Validation**
- **SQL Injection Prevention**: Regex validation blocks dangerous operations
- **Read-Only Enforcement**: Only SELECT statements allowed
- **Input Sanitization**: Parameterized queries prevent code injection
- **Error Isolation**: Agent failures don't crash the entire system

#### **Response Synthesis**
The Synthesizer Node intelligently formats responses based on agent type:
- **Database Responses**: User-friendly formatting of tabular data
- **RAG Responses**: Contextual answers with source citations
- **Error Handling**: Graceful fallbacks with informative messages

## ⚡ Features

### Database Agent
- **NL2SQL Translation**: Converts natural language to SQL queries
- **SQL Validation**: Ensures only safe, read-only operations
- **User Eligibility**: Automatic credit card recommendations
- **Transaction Analysis**: User spending patterns and history

### RAG Agent  
- **Knowledge Base**: Comprehensive bank policies and product information
- **Semantic Search**: FAISS-powered document retrieval
- **Contextual Answers**: LLM-generated responses with citations
- **Product Information**: Detailed credit card benefits and features

### Supervisor Agent
- **Intelligent Routing**: Automatically routes queries to the right agent
- **LangGraph Orchestration**: State-based workflow management
- **Response Synthesis**: Unified response formatting
- **Error Handling**: Graceful fallbacks and error recovery

### Streamlit Frontend Features
- **🗄️ Database Tables**: Interactive table browser with pagination and CSV export
- **💬 General Assistant**: Multi-agent query processing interface
- **✅ Eligibility Check**: One-click credit card qualification assessment
- **📝 Data Entry**: Add/update customers and transactions
- **📊 System Status**: Real-time agent and database health monitoring

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- PostgreSQL database
- OpenAI API key

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd Multi-Agent-Generative-AI-Banking-Assistant
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables**
```bash
cp env_example.txt .env
# Edit .env with your settings:
OPENAI_API_KEY=your_openai_api_key_here
DATABASE_URL=postgresql://username:password@localhost:5432/banking_assistant
```

4. **Set up PostgreSQL database**
```bash
# Install PostgreSQL (macOS)
brew install postgresql
brew services start postgresql

# Create database and user
createdb banking_assistant
psql banking_assistant -f database/schema.sql
```

5. **Start the FastAPI server**
```bash
python main.py
```

6. **Launch the Streamlit UI** (in a new terminal)
```bash
streamlit run streamlit_app.py
```

## 📊 Database Schema

### Tables
- **users**: User profiles with credit scores, income, employment status
- **transactions**: Transaction history and spending patterns  
- **credit_cards**: Active credit cards and limits
- **user_eligibility**: View combining user data with card recommendations

### Sample Data
The system includes 10 sample users with realistic financial profiles and transaction histories.

## 🎯 Usage Examples

### 💬 General Assistant Mode (Automatic Routing)
The Supervisor Agent automatically determines which specialist to use:

```
Query: "What credit card am I eligible for?"
Flow: User → Supervisor → Router → Database Agent → Synthesizer
Process:
1. Router analyzes query (contains "I" = personal)
2. Routes to Database Agent
3. Converts to SQL: "SELECT * FROM user_eligibility WHERE email = 'user@email.com'"
4. Executes query and formats response
Returns: "Based on your credit score of 780 and annual income of $120,000, you are eligible for our Elite credit card..."
```

```
Query: "What are the benefits of the Platinum card?"
Flow: User → Supervisor → Router → RAG Agent → Synthesizer  
Process:
1. Router analyzes query (general information)
2. Routes to RAG Agent
3. Performs vector similarity search in knowledge base
4. Retrieves relevant documents and generates contextual answer
Returns: "Platinum offers 3x reward points on travel and dining, airport lounge access, no foreign transaction fees..."
```

### 🗄️ Database Tables Browser
Interactive exploration of database tables with advanced features:

- **Table Selection**: Choose from users, transactions, credit_cards tables
- **Pagination**: Navigate large datasets (10/25/50/100 records per page)
- **Schema Viewing**: Examine table structure and column types
- **Quick Actions**: 
  - Count total records
  - View top credit scores (users table)
  - Show recent transactions with user names
- **CSV Export**: Download filtered data for analysis

### ✅ Direct Eligibility Check
```
Input: user_email = "john.doe@email.com"
Process: Direct Database Agent call → user_eligibility view query
Returns: Detailed eligibility analysis with recommended card type
```

### 📝 Data Management
Secure data entry interface with validation:
- **Add New Customers**: Full profile creation with credit assessment
- **Update Profiles**: Modify existing customer information
- **Transaction Entry**: Record new transactions with categorization

## 🛠️ API Endpoints

### Main Endpoints
- `POST /query` - General query processing through supervisor
- `POST /eligibility` - Credit card eligibility check
- `POST /card-info` - Credit card information lookup
- `POST /db-query` - Direct database queries
- `POST /rag-query` - Direct knowledge base queries

### Utility Endpoints
- `GET /health` - Health check
- `GET /system-status` - Agent and system status
- `GET /sample-queries` - Example queries for testing
- `GET /docs` - Interactive API documentation

## 🔧 Configuration

### Environment Variables
```bash
# Required
OPENAI_API_KEY=your_api_key

# Database (optional - defaults provided)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=banking_assistant
DB_USER=postgres
DB_PASSWORD=password

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
```

### Model Configuration
- **LLM Model**: GPT-3.5-turbo (configurable)
- **Embedding Model**: text-embedding-3-large
- **Vector Store**: FAISS with 384-dimensional embeddings
- **Temperature**: 0.1 for consistent responses

## 🏦 Credit Card Eligibility Rules

| Card Type | Min Credit Score | Min Income | Features |
|-----------|------------------|------------|----------|
| Classic   | 650              | $25,000    | 1% cashback, no annual fee |
| Gold      | 700              | $50,000    | 2% on groceries/gas, purchase protection |
| Platinum  | 750              | $75,000    | 3% on travel/dining, lounge access |
| Elite     | 780              | $100,000   | 4% on travel, unlimited lounge access |

## 🧪 Testing

### Sample Users
- `john.doe@email.com` - High income, eligible for Elite
- `jane.smith@email.com` - Good profile, eligible for Gold  
- `sarah.wilson@email.com` - Self-employed, eligible for Elite
- `chris.lee@email.com` - High income, eligible for Elite

### Sample Queries

**Database Queries (User-specific):**
- "What credit card am I eligible for?"
- "Show me my recent transactions"
- "What is my credit score?"
- "Am I eligible for a Platinum card?"

**Knowledge Base Queries (General):**
- "What are the benefits of the Platinum credit card?"
- "What are the interest rates for different cards?"
- "How do I apply for a credit card?"
- "What documents are required for application?"

## 🔐 Security Features

### SQL Injection Prevention
- **Query Validation**: Regex-based detection of dangerous operations
- **Read-only Enforcement**: Only SELECT statements allowed
- **Parameterized Queries**: Safe SQL execution with pandas

### API Security
- **CORS Configuration**: Controlled cross-origin requests
- **Error Handling**: Graceful error responses without data leakage
- **Input Validation**: Pydantic models for request validation

## 🔍 Troubleshooting

### Common Issues

1. **"Database connection failed"**
   - Ensure PostgreSQL is running: `brew services start postgresql`
   - Check database credentials in `.env` file
   - Verify database exists: `psql -l | grep banking_assistant`

2. **"OpenAI API key not found"**
   - Set environment variable: `export OPENAI_API_KEY=your_key`
   - Or add to `.env` file: `OPENAI_API_KEY=your_key`

3. **"Vector store creation failed"**
   - Check if `knowledge_base.txt` exists
   - Ensure sentence-transformers model downloads correctly
   - Verify FAISS installation: `pip install faiss-cpu`

4. **"Agent routing errors"**
   - Check LangGraph installation: `pip install langgraph`
   - Verify all agents initialize correctly in logs
   - Test individual agents through direct endpoints

5. **"Database Tables showing no data"**
   - Ensure database schema is loaded: `psql banking_assistant -f database/schema.sql`
   - Check if tables exist: `psql banking_assistant -c "\dt"`
   - Verify sample data: `psql banking_assistant -c "SELECT COUNT(*) FROM users;"`
   - Test database connection in API: `curl -X POST "http://localhost:8000/db-query" -H "Content-Type: application/json" -d '{"query": "SELECT version();"}'`

### Debug Mode
```bash
# Enable debug logging
export DEBUG=True
python main.py
```

### Health Checks
```bash
# Check API health
curl http://localhost:8000/health

# Check system status  
curl http://localhost:8000/system-status
```

## 📈 Performance Optimization

### Vector Store Optimization
- **Chunking Strategy**: 1000 chars with 200 char overlap
- **Embedding Caching**: Store embeddings for faster retrieval
- **Index Type**: FAISS L2 distance for semantic similarity

### Database Optimization
- **Indexes**: Created on credit_score, income, employment_status
- **Views**: Pre-computed user_eligibility for faster queries
- **Connection Pooling**: Efficient database connections

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes and add tests
4. Commit changes: `git commit -am 'Add feature'`
5. Push to branch: `git push origin feature-name`  
6. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **LangChain** - Framework for building LLM applications
- **LangGraph** - Multi-agent orchestration capabilities
- **FastAPI** - Modern, fast web framework for APIs
- **Streamlit** - Rapid web app development for ML/AI
- **FAISS** - Efficient similarity search and clustering
