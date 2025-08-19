"""
Configuration settings for the Banking Assistant
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration
DATABASE_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME", "banking_assistant"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "password"),
}

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"postgresql://{DATABASE_CONFIG['user']}:{DATABASE_CONFIG['password']}@"
    f"{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/"
    f"{DATABASE_CONFIG['database']}",
)

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Model Configuration
MODEL_CONFIG = {
    "llm_model": "gpt-3.5-turbo",
    "embedding_model": "text-embedding-3-large",
    "temperature": 0.1,
    "max_tokens": 2000,
}

# Vector Store Configuration
VECTOR_STORE_CONFIG = {"chunk_size": 1000, "chunk_overlap": 200, "top_k": 5}

# API Configuration
API_CONFIG = {"host": "0.0.0.0", "port": 8000, "debug": True}

# Knowledge Base Path
KNOWLEDGE_BASE_PATH = "knowledge_base.txt"
