# Multi-Agent Banking Assistant API Documentation

## Overview

The Multi-Agent Banking Assistant API is a high-performance, scalable FastAPI application designed for intelligent banking assistance. It uses a multi-agent architecture with advanced system design principles to provide fast, reliable, and secure banking services.

## Architecture

### High-Level System Design

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Load Balancer │    │     CDN/WAF     │    │   API Gateway   │
│    (Nginx)      │────│   (Cloudflare)  │────│   (Optional)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                        │
┌───────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│  │   Rate Limiting │  │   Security      │  │   Monitoring    │   │
│  │   Middleware    │  │   Middleware    │  │   Middleware    │   │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│  │   Supervisor    │  │   Database      │  │      RAG        │   │
│  │     Agent       │  │     Agent       │  │     Agent       │   │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘   │
└───────────────────────────────────────────────────────────────────┘
                                │
    ┌───────────────────────────┼───────────────────────────┐
    │                           │                           │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   PostgreSQL    │    │      Redis      │    │  Vector Store   │
│   (Primary DB)  │    │    (Cache)      │    │    (FAISS)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Key Features

- **Async/Await Architecture**: All operations are asynchronous for maximum performance
- **Connection Pooling**: Optimized database and Redis connection management
- **Multi-Agent System**: Intelligent routing between specialized agents
- **Caching Strategy**: Multi-layered caching with Redis and in-memory caches
- **Security**: Comprehensive security middleware with input sanitization
- **Monitoring**: Real-time metrics, health checks, and alerting
- **Rate Limiting**: Intelligent rate limiting to prevent abuse
- **Scalability**: Designed for horizontal scaling with load balancers

## API Endpoints

### Core Endpoints

#### 1. General Query Processing
```http
POST /query
```

**Description**: Main endpoint for processing natural language queries through the multi-agent system.

**Request Body**:
```json
{
  "query": "What credit card am I eligible for?",
  "user_email": "john.doe@email.com",
  "include_context": true
}
```

**Response**:
```json
{
  "success": true,
  "answer": "Based on your profile, you are eligible for the Platinum credit card.",
  "agent_used": "Database Agent",
  "query_type": "User Data Query",
  "user_data": {
    "name": "John Doe",
    "credit_score": 780,
    "recommended_card": "Platinum"
  },
  "processing_time": 0.45
}
```

**Rate Limit**: 30 requests/minute per IP

#### 2. Credit Card Eligibility Check
```http
POST /eligibility
```

**Description**: Check credit card eligibility for a specific user.

**Request Body**:
```json
{
  "user_email": "john.doe@email.com",
  "card_type": "Platinum"
}
```

**Response**:
```json
{
  "success": true,
  "user_data": {
    "name": "John Doe",
    "email": "john.doe@email.com",
    "credit_score": 780,
    "income": 120000.00,
    "recommended_card": "Platinum"
  },
  "eligibility_explanation": "Based on your credit score of 780 and annual income of $120,000.00, you qualify for our Platinum card, which offers excellent rewards and travel benefits."
}
```

**Rate Limit**: 20 requests/minute per IP

#### 3. Database Queries
```http
POST /db-query
```

**Description**: Execute database queries with natural language processing or direct SQL.

**Request Body**:
```json
{
  "query": "Show me recent transactions for john.doe@email.com",
  "user_email": "john.doe@email.com",
  "is_direct_sql": false,
  "limit": 10
}
```

**Response**:
```json
{
  "success": true,
  "results": [
    {
      "id": 1,
      "amount": 1250.00,
      "category": "travel",
      "description": "Flight booking",
      "transaction_date": "2024-01-15T10:30:00"
    }
  ],
  "count": 1,
  "sql_query": "SELECT * FROM transactions WHERE user_id = (SELECT id FROM users WHERE email = 'john.doe@email.com') ORDER BY transaction_date DESC LIMIT 10"
}
```

**Rate Limit**: 25 requests/minute per IP

#### 4. Knowledge Base Queries (RAG)
```http
POST /rag-query
```

**Description**: Query the knowledge base using RAG for general banking information.

**Request Body**:
```json
{
  "query": "What are the benefits of the Platinum credit card?",
  "top_k": 5
}
```

**Response**:
```json
{
  "success": true,
  "answer": "The Platinum credit card offers premium benefits including 2x points on all purchases, airport lounge access, travel insurance, concierge service, and no foreign transaction fees.",
  "sources": ["doc_0_chunk_1", "doc_2_chunk_3"],
  "num_sources": 2
}
```

**Rate Limit**: 40 requests/minute per IP

#### 5. Card Information
```http
POST /card-info
```

**Description**: Get detailed information about specific credit card types.

**Request Body**:
```json
{
  "card_type": "Platinum",
  "include_requirements": true,
  "include_fees": true
}
```

**Response**:
```json
{
  "success": true,
  "card_type": "Platinum",
  "benefits": [
    "2x points on all purchases",
    "Airport lounge access",
    "Travel insurance",
    "Concierge service"
  ],
  "requirements": {
    "minimum_credit_score": 750,
    "minimum_income": 75000
  },
  "fees": {
    "annual_fee": 195.00,
    "foreign_transaction_fee": 0.00
  }
}
```

**Rate Limit**: 50 requests/minute per IP

### Data Management Endpoints

#### 6. Data Management
```http
POST /data-management
```

**Description**: Secure data management operations for users and transactions.

**Request Body** (Insert User):
```json
{
  "operation": "insert_user",
  "data": {
    "name": "Jane Smith",
    "email": "jane.smith@email.com",
    "credit_score": 720,
    "income": 85000.00,
    "employment_status": "full-time",
    "employment_length_months": 24,
    "spending_pattern": "moderate"
  }
}
```

**Request Body** (Insert Transaction):
```json
{
  "operation": "insert_transaction",
  "data": {
    "user_email": "jane.smith@email.com",
    "amount": 125.50,
    "category": "dining",
    "description": "Restaurant dinner",
    "transaction_date": "2024-01-15"
  }
}
```

**Response**:
```json
{
  "success": true,
  "message": "User created successfully",
  "created_id": 123
}
```

**Rate Limit**: 15 requests/minute per IP

### Batch Operations

#### 7. Batch Query Processing
```http
POST /batch-query
```

**Description**: Process multiple queries in a single request for efficiency.

**Request Body**:
```json
{
  "queries": [
    {
      "query": "What is my credit score?",
      "user_email": "john.doe@email.com"
    },
    {
      "query": "Show my recent transactions",
      "user_email": "john.doe@email.com"
    }
  ],
  "parallel_processing": true
}
```

**Response**:
```json
{
  "success": true,
  "results": [
    {
      "success": true,
      "answer": "Your credit score is 780",
      "query_index": 0
    },
    {
      "success": true,
      "answer": "Here are your recent transactions...",
      "query_index": 1
    }
  ],
  "total_queries": 2,
  "processing_time": 0.89
}
```

**Rate Limit**: 5 requests/minute per IP (Maximum 10 queries per batch)

### System Monitoring Endpoints

#### 8. Health Check
```http
GET /health
```

**Description**: Basic health check endpoint.

**Response**:
```json
{
  "status": "healthy",
  "timestamp": 1704067200.123
}
```

#### 9. System Status
```http
GET /system-status
```

**Description**: Comprehensive system status including all components.

**Response**:
```json
{
  "status": "operational",
  "timestamp": 1704067200.123,
  "uptime": 86400.5,
  "version": "2.0.0",
  "database": {
    "status": "healthy",
    "connected": true,
    "response_time": 0.045,
    "pool_stats": {
      "size": 20,
      "checked_out": 3,
      "overflow": 0
    }
  },
  "cache": {
    "status": "healthy",
    "connected": true,
    "hit_rate": 78.5,
    "memory_usage": "256MB"
  },
  "agents": {
    "supervisor": "active",
    "database_agent": "active",
    "rag_agent": "active"
  },
  "vector_store": {
    "documents_loaded": 50,
    "chunks_created": 245,
    "vector_store_ready": true
  }
}
```

#### 10. Metrics
```http
GET /metrics
```

**Description**: Get detailed API performance metrics.

**Response**:
```json
{
  "success": true,
  "metrics": {
    "total_requests": 15420,
    "requests_per_endpoint": {
      "/query": 8500,
      "/eligibility": 3200,
      "/db-query": 2100
    },
    "avg_response_time": 0.234,
    "error_rate": 1.2,
    "cache_hit_rate": 78.5,
    "active_connections": 12
  }
}
```

### WebSocket Endpoint

#### 11. Real-time Query Processing
```
WS /ws/query
```

**Description**: WebSocket endpoint for real-time query processing.

**Message Format**:
```json
{
  "query": "What is my account balance?",
  "user_context": {
    "email": "john.doe@email.com"
  }
}
```

## Authentication & Security

### Security Headers
All responses include security headers:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Strict-Transport-Security: max-age=31536000`
- `X-Request-ID: <unique-request-id>`

### Input Sanitization
- HTML content is automatically sanitized
- SQL injection protection through parameterized queries
- Request size limits (10MB max)
- String length limits (10,000 characters max)

### Rate Limiting
- Per-IP rate limiting with different limits per endpoint
- 429 status code returned when limits exceeded
- Rate limit headers included in responses:
  - `X-RateLimit-Limit`
  - `X-RateLimit-Remaining`
  - `X-RateLimit-Reset`

## Error Handling

### Standard Error Response Format
```json
{
  "success": false,
  "error": "Error description",
  "error_code": "VALIDATION_ERROR",
  "details": {
    "field": "email",
    "message": "Invalid email format"
  },
  "timestamp": 1704067200.123,
  "request_id": "req_123456789"
}
```

### HTTP Status Codes
- `200`: Success
- `400`: Bad Request (validation errors)
- `401`: Unauthorized
- `403`: Forbidden
- `404`: Not Found
- `413`: Request Too Large
- `429`: Too Many Requests (rate limited)
- `500`: Internal Server Error
- `503`: Service Unavailable

## Performance Optimizations

### Caching Strategy
1. **Redis Cache**: Primary cache for frequently accessed data
   - Query results: 5-30 minutes TTL
   - User eligibility: 10 minutes TTL
   - Card information: 1 hour TTL

2. **In-Memory Cache**: Secondary cache for agent responses
   - LRU eviction policy
   - 1000 items maximum per cache

### Database Optimizations
- Connection pooling (20 connections, 30 overflow)
- Async PostgreSQL with asyncpg
- Query result streaming for large datasets
- Automatic query validation and sanitization

### Agent Optimizations
- Async agent processing
- Concurrent query handling
- Intelligent query routing
- Response caching at agent level

## Deployment Guide

### Environment Variables
```bash
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=banking_assistant
DB_USER=your_user
DB_PASSWORD=your_password

# Redis
REDIS_URL=redis://localhost:6379

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_DEBUG=false
```

### Docker Deployment
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements_api.txt .
RUN pip install --no-cache-dir -r requirements_api.txt

COPY api/ ./api/
COPY config.py .
COPY knowledge_base.txt .

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### Production Deployment
```bash
# Install dependencies
pip install -r requirements_api.txt

# Run with Gunicorn + Uvicorn workers
gunicorn api.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Or run directly with Uvicorn
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4 --access-log
```

### Load Balancer Configuration (Nginx)
```nginx
upstream banking_api {
    server 127.0.0.1:8000;
    server 127.0.0.1:8001;
    server 127.0.0.1:8002;
    server 127.0.0.1:8003;
}

server {
    listen 80;
    server_name api.bankingassistant.com;

    location / {
        proxy_pass http://banking_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Monitoring & Observability

### Health Monitoring
- Real-time health checks for all components
- Automatic alerting for degraded services
- Performance metrics collection
- System resource monitoring

### Logging
- Structured JSON logging
- Request/response logging with sanitization
- Error tracking with stack traces
- Performance logging for slow requests

### Metrics
- Request count per endpoint
- Response time percentiles
- Error rates and types
- Cache hit/miss ratios
- Database connection pool stats
- System resource utilization

## API Client Examples

### Python Client
```python
import asyncio
import aiohttp

class BankingAPIClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()
    
    async def query(self, query_text, user_email=None):
        data = {"query": query_text}
        if user_email:
            data["user_email"] = user_email
        
        async with self.session.post(f"{self.base_url}/query", json=data) as response:
            return await response.json()
    
    async def check_eligibility(self, user_email):
        data = {"user_email": user_email}
        async with self.session.post(f"{self.base_url}/eligibility", json=data) as response:
            return await response.json()

# Usage
async def main():
    async with BankingAPIClient() as client:
        result = await client.query("What credit card am I eligible for?", "john.doe@email.com")
        print(result)

asyncio.run(main())
```

### JavaScript Client
```javascript
class BankingAPIClient {
    constructor(baseUrl = 'http://localhost:8000') {
        this.baseUrl = baseUrl;
    }
    
    async query(queryText, userEmail = null) {
        const data = { query: queryText };
        if (userEmail) {
            data.user_email = userEmail;
        }
        
        const response = await fetch(`${this.baseUrl}/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data),
        });
        
        return await response.json();
    }
    
    async checkEligibility(userEmail) {
        const response = await fetch(`${this.baseUrl}/eligibility`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ user_email: userEmail }),
        });
        
        return await response.json();
    }
}

// Usage
const client = new BankingAPIClient();
client.query("What are the benefits of Platinum card?")
    .then(result => console.log(result));
```

## Testing

### Unit Tests
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=api --cov-report=html

# Run specific test file
pytest tests/test_agents.py
```

### Load Testing
```bash
# Using Apache Bench
ab -n 1000 -c 10 -H "Content-Type: application/json" -p query.json http://localhost:8000/query

# Using wrk
wrk -t12 -c400 -d30s --script=query.lua http://localhost:8000/query
```

## Support & Troubleshooting

### Common Issues

1. **High Response Times**
   - Check database connection pool utilization
   - Verify Redis cache connectivity
   - Monitor system resources (CPU, memory)

2. **Rate Limiting Issues**
   - Implement exponential backoff in clients
   - Consider request batching
   - Monitor rate limit headers

3. **Database Connection Errors**
   - Check PostgreSQL server status
   - Verify connection pool configuration
   - Monitor database logs

### Debug Mode
Set `API_DEBUG=true` for detailed logging and error messages (development only).

### Contact
For technical support or questions about the API, please contact the development team.

---

*This documentation is automatically updated with each API release. Last updated: January 2024*
