# Multi-Agent Banking Assistant

A sophisticated banking assistant built with **LangChain + LangGraph + FastAPI** that uses multiple specialized AI agents to handle different types of queries.

## 🏗️ Architecture Overview

### System Components

1. **Supervisor Agent** - Routes queries to appropriate specialists using LangGraph
2. **Database Agent** - Handles user-specific queries (eligibility, transactions, account info)
3. **RAG Agent** - Processes general knowledge queries (policies, benefits, FAQs)
4. **FastAPI Backend** - RESTful API with comprehensive endpoints
5. **Streamlit Frontend** - User-friendly web interface

### Multi-Agent Workflow

```
User Query → Supervisor Agent → Router → Specialized Agent → Response Synthesis
                    ↓
            ┌─── Database Agent ───┐
            │   • NL2SQL conversion │
            │   • SQL validation   │
            │   • Read-only queries │
            └─────────────────────┘
                    ↓
            ┌──── RAG Agent ────┐
            │   • Document loading │
            │   • FAISS vector store│
            │   • Semantic search  │
            │   • LLM answering    │
            └─────────────────────┘
```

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

### General Assistant Mode
```
Query: "What credit card am I eligible for?"
→ Routes to Database Agent
→ Returns: "Based on your credit score of 780 and annual income of $120,000, you are eligible for our Elite credit card..."
```

### Knowledge Base Queries
```
Query: "What are the benefits of the Platinum card?"
→ Routes to RAG Agent  
→ Returns: "Platinum offers 3x reward points on travel and dining, airport lounge access..."
```

### Direct Database Queries
```
Query: "Show my recent transactions"
→ Database Agent converts to SQL
→ Returns formatted transaction history
```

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
