#!/usr/bin/env python3
"""
Run script for Multi-Agent Banking Assistant
Starts both FastAPI server and Streamlit UI
"""
import subprocess
import sys
import time
import os
from pathlib import Path


def check_requirements():
    """Check if required files exist"""
    required_files = [
        "main.py",
        "streamlit_app.py",
        "requirements.txt",
        "knowledge_base.txt",
    ]

    missing_files = []
    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)

    if missing_files:
        print(f"❌ Missing required files: {', '.join(missing_files)}")
        return False

    return True


def check_env_vars():
    """Check if environment variables are set"""
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set in environment")
        env_file = Path(".env")
        if env_file.exists():
            print("✅ Found .env file - environment variables should be loaded")
        else:
            print(
                "❌ No .env file found. Please create one with your " "OpenAI API key"
            )
            return False
    else:
        print("✅ OPENAI_API_KEY found in environment")

    return True


def start_fastapi():
    """Start FastAPI server"""
    print("🚀 Starting FastAPI server...")
    try:
        process = subprocess.Popen(
            [sys.executable, "main.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return process
    except Exception as e:
        print(f"❌ Failed to start FastAPI: {e}")
        return None


def start_streamlit():
    """Start Streamlit UI"""
    print("🎨 Starting Streamlit UI...")
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "streamlit_app.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return process
    except Exception as e:
        print(f"❌ Failed to start Streamlit: {e}")
        return None


def main():
    """Main function"""
    print("🏦 Multi-Agent Banking Assistant")
    print("=" * 40)

    # Check requirements
    if not check_requirements():
        print("\n❌ Prerequisites not met. Please run setup.py first.")
        return 1

    if not check_env_vars():
        print("\n❌ Environment setup incomplete.")
        return 1

    # Start processes
    fastapi_process = start_fastapi()
    if not fastapi_process:
        return 1

    # Wait a bit for FastAPI to start
    print("⏳ Waiting for FastAPI to start...")
    time.sleep(3)

    streamlit_process = start_streamlit()
    if not streamlit_process:
        fastapi_process.terminate()
        return 1

    print("\n✅ Both services started successfully!")
    print("\n🔗 Access Points:")
    print("   FastAPI Server: http://localhost:8000")
    print("   API Documentation: http://localhost:8000/docs")
    print("   Streamlit UI: http://localhost:8501")
    print("\n💡 Press Ctrl+C to stop all services")

    try:
        # Wait for processes
        while True:
            # Check if processes are still running
            if fastapi_process.poll() is not None:
                print("❌ FastAPI process terminated")
                break
            if streamlit_process.poll() is not None:
                print("❌ Streamlit process terminated")
                break
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n🛑 Shutting down services...")

        # Terminate processes gracefully
        fastapi_process.terminate()
        streamlit_process.terminate()

        # Wait for termination
        fastapi_process.wait(timeout=5)
        streamlit_process.wait(timeout=5)

        print("✅ All services stopped")

    return 0


if __name__ == "__main__":
    sys.exit(main())
