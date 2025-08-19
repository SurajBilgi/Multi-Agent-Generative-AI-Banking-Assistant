#!/usr/bin/env python3
"""
Setup script for Multi-Agent Banking Assistant
"""
import os
import subprocess
import sys
import shutil
from pathlib import Path


def run_command(command, description):
    """Run a shell command and handle errors"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(
            command, shell=True, check=True, capture_output=True, text=True
        )
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e.stderr}")
        return False


def check_python_version():
    """Check if Python version is 3.8+"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ is required")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")
    return True


def check_postgresql():
    """Check if PostgreSQL is installed and running"""
    # Check if PostgreSQL is installed
    if shutil.which("psql") is None:
        print("❌ PostgreSQL not found. Please install PostgreSQL first.")
        print("   macOS: brew install postgresql")
        print("   Ubuntu: sudo apt-get install postgresql postgresql-contrib")
        return False

    # Check if PostgreSQL is running
    try:
        subprocess.run(["pg_isready"], check=True, capture_output=True)
        print("✅ PostgreSQL is running")
        return True
    except subprocess.CalledProcessError:
        print("⚠️  PostgreSQL is installed but not running")
        print("   Try: brew services start postgresql")
        return False


def install_dependencies():
    """Install Python dependencies"""
    if not run_command(
        "pip install -r requirements.txt", "Installing Python dependencies"
    ):
        return False
    return True


def setup_environment():
    """Setup environment variables"""
    env_file = Path(".env")
    env_example = Path("env_example.txt")

    if env_file.exists():
        print("✅ .env file already exists")
        return True

    if env_example.exists():
        shutil.copy(env_example, env_file)
        print("📝 Created .env file from template")
        print(
            "⚠️  Please edit .env file with your OpenAI API key and database credentials"
        )
        return True
    else:
        # Create a basic .env file
        env_content = """# Multi-Agent Banking Assistant Environment Variables
OPENAI_API_KEY=your_openai_api_key_here
DATABASE_URL=postgresql://postgres:password@localhost:5432/banking_assistant
DB_HOST=localhost
DB_PORT=5432
DB_NAME=banking_assistant
DB_USER=postgres
DB_PASSWORD=password
"""
        with open(env_file, "w") as f:
            f.write(env_content)
        print("📝 Created .env file with defaults")
        print("⚠️  Please edit .env file with your actual credentials")
        return True


def setup_database():
    """Setup PostgreSQL database"""
    print("\n🗃️  Setting up database...")

    # Check if database exists
    check_db_cmd = "psql -lqt | cut -d \\| -f 1 | grep -qw banking_assistant"
    if subprocess.run(check_db_cmd, shell=True).returncode == 0:
        print("✅ Database 'banking_assistant' already exists")
    else:
        # Create database
        if not run_command("createdb banking_assistant", "Creating database"):
            return False

    # Run schema setup
    schema_file = Path("database/schema.sql")
    if schema_file.exists():
        if not run_command(
            f"psql banking_assistant -f {schema_file}", "Setting up database schema"
        ):
            return False
    else:
        print("⚠️  Database schema file not found. Skipping schema setup.")

    return True


def verify_setup():
    """Verify the setup by testing imports"""
    print("\n🔍 Verifying setup...")

    try:
        import langchain

        print("✅ LangChain imported successfully")
    except ImportError:
        print("❌ LangChain import failed")
        return False

    try:
        import langgraph

        print("✅ LangGraph imported successfully")
    except ImportError:
        print("❌ LangGraph import failed")
        return False

    try:
        import fastapi

        print("✅ FastAPI imported successfully")
    except ImportError:
        print("❌ FastAPI import failed")
        return False

    try:
        import streamlit

        print("✅ Streamlit imported successfully")
    except ImportError:
        print("❌ Streamlit import failed")
        return False

    try:
        import faiss

        print("✅ FAISS imported successfully")
    except ImportError:
        print("❌ FAISS import failed")
        return False

    return True


def main():
    """Main setup function"""
    print("🏦 Multi-Agent Banking Assistant Setup")
    print("=" * 50)

    # Check prerequisites
    if not check_python_version():
        return False

    if not check_postgresql():
        print(
            "\n⚠️  PostgreSQL setup required. Please install and start PostgreSQL, then run setup again."
        )
        return False

    # Install dependencies
    if not install_dependencies():
        return False

    # Setup environment
    if not setup_environment():
        return False

    # Setup database
    if not setup_database():
        return False

    # Verify setup
    if not verify_setup():
        return False

    # Success message
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Edit .env file with your OpenAI API key")
    print("2. Start the API server: python main.py")
    print("3. Start the UI (new terminal): streamlit run streamlit_app.py")
    print("\n📚 Documentation:")
    print("- API docs: http://localhost:8000/docs")
    print("- Streamlit UI: http://localhost:8501")
    print("- README.md for detailed instructions")

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
