"""
Streamlit UI for Multi-Agent Banking Assistant
"""

import streamlit as st
import requests
import json
from typing import Dict, Any
import pandas as pd

# Page configuration
st.set_page_config(
    page_title="Multi-Agent Banking Assistant",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# API base URL
API_BASE_URL = "http://localhost:8000"


def call_api(endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Call the FastAPI backend"""
    try:
        response = requests.post(f"{API_BASE_URL}{endpoint}", json=data)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": str(e)}


def display_response(response: Dict[str, Any]):
    """Display API response in a formatted way"""
    if response.get("success", False):
        st.success("✅ Query processed successfully!")

        # Display answer
        st.markdown("### 💬 Answer")
        st.write(response.get("answer", "No answer available"))

        # Display agent information
        if response.get("agent_used"):
            st.info(f"🤖 Processed by: {response['agent_used']}")

        # Display user data if available
        if response.get("user_data"):
            st.markdown("### 📊 User Data")
            user_data = response["user_data"]

            if isinstance(user_data, dict) and "results" in user_data:
                # Display as table
                df = pd.DataFrame(user_data["results"])
                st.dataframe(df, use_container_width=True)
            elif isinstance(user_data, dict):
                # Display as key-value pairs
                for key, value in user_data.items():
                    if key not in ["id", "user_id"]:
                        formatted_key = key.replace("_", " ").title()
                        if isinstance(value, (int, float)) and "income" in key:
                            st.write(f"**{formatted_key}:** ${value:,.2f}")
                        else:
                            st.write(f"**{formatted_key}:** {value}")

        # Display sources if available
        if response.get("sources"):
            st.markdown("### 📚 Sources")
            for i, source in enumerate(response["sources"], 1):
                st.write(f"{i}. {source}")

    else:
        st.error("❌ Error processing query")
        if response.get("error"):
            st.error(f"Error: {response['error']}")


def main():
    """Main Streamlit application"""

    # Title and description
    st.title("🏦 Multi-Agent Banking Assistant")
    st.markdown(
        """
    Welcome to the Multi-Agent Banking Assistant! This AI-powered system can help you with:
    - **Credit card eligibility** checks
    - **Account information** and transaction history
    - **Bank policies** and product information
    - **General banking** questions and FAQs
    """
    )

    # Sidebar for navigation
    st.sidebar.title("Navigation")
    app_mode = st.sidebar.selectbox(
        "Choose the app mode",
        [
            "💬 General Assistant",
            "✅ Eligibility Check",
            "💳 Card Information",
            "🗃️ Database Query",
            "📚 Knowledge Base Query",
            "📊 System Status",
        ],
    )

    # Sample users for testing
    st.sidebar.markdown("### 👥 Sample Users")
    sample_users = [
        "john.doe@email.com",
        "jane.smith@email.com",
        "sarah.wilson@email.com",
        "chris.lee@email.com",
    ]

    selected_user = st.sidebar.selectbox(
        "Select a sample user (optional)", [""] + sample_users
    )

    # Main content area
    if app_mode == "💬 General Assistant":
        st.header("General Banking Assistant")
        st.markdown(
            "Ask any banking-related question and let our AI route it to the right specialist!"
        )

        # Query input
        user_query = st.text_area(
            "Your Question:",
            placeholder="e.g., What credit card am I eligible for? or What are the benefits of Platinum card?",
            height=100,
        )

        # User email input
        user_email = st.text_input(
            "Your Email (optional, for personalized responses):",
            value=selected_user,
            placeholder="user@example.com",
        )

        if st.button("🚀 Ask Assistant", type="primary"):
            if user_query.strip():
                with st.spinner("Processing your question..."):
                    data = {"query": user_query}
                    if user_email.strip():
                        data["user_email"] = user_email

                    response = call_api("/query", data)
                    display_response(response)
            else:
                st.warning("Please enter a question.")

    elif app_mode == "✅ Eligibility Check":
        st.header("Credit Card Eligibility Check")
        st.markdown(
            "Check your eligibility for different credit card types based on your profile."
        )

        user_email = st.text_input(
            "Your Email Address:", value=selected_user, placeholder="user@example.com"
        )

        if st.button("🔍 Check Eligibility", type="primary"):
            if user_email.strip():
                with st.spinner("Checking eligibility..."):
                    response = call_api("/eligibility", {"user_email": user_email})
                    display_response(response)
            else:
                st.warning("Please enter your email address.")

    elif app_mode == "💳 Card Information":
        st.header("Credit Card Information")
        st.markdown("Get detailed information about our credit card products.")

        card_types = ["Classic", "Gold", "Platinum", "Elite"]
        selected_card = st.selectbox("Select Credit Card Type:", card_types)

        if st.button("📋 Get Card Info", type="primary"):
            with st.spinner(f"Getting {selected_card} card information..."):
                response = call_api("/card-info", {"card_type": selected_card})
                display_response(response)

    elif app_mode == "🗃️ Database Query":
        st.header("Direct Database Query")
        st.markdown("Query user-specific data directly from the database.")

        st.info(
            "💡 This mode is for specific user data queries like transactions, account details, etc."
        )

        user_query = st.text_area(
            "Database Query:",
            placeholder="e.g., Show my recent transactions, What is my credit score?",
            height=100,
        )

        user_email = st.text_input(
            "Your Email:", value=selected_user, placeholder="user@example.com"
        )

        if st.button("🔍 Query Database", type="primary"):
            if user_query.strip():
                with st.spinner("Querying database..."):
                    data = {"query": user_query}
                    if user_email.strip():
                        data["user_email"] = user_email

                    response = call_api("/db-query", data)
                    display_response(response)
            else:
                st.warning("Please enter a query.")

    elif app_mode == "📚 Knowledge Base Query":
        st.header("Knowledge Base Query")
        st.markdown(
            "Search our knowledge base for general banking information and policies."
        )

        st.info(
            "💡 This mode is for general questions about bank policies, card benefits, FAQs, etc."
        )

        user_query = st.text_area(
            "Knowledge Base Query:",
            placeholder="e.g., What are the benefits of Platinum card? What are the interest rates?",
            height=100,
        )

        if st.button("🔍 Search Knowledge Base", type="primary"):
            if user_query.strip():
                with st.spinner("Searching knowledge base..."):
                    response = call_api("/rag-query", {"query": user_query})
                    display_response(response)
            else:
                st.warning("Please enter a query.")

    elif app_mode == "📊 System Status":
        st.header("System Status")
        st.markdown("Check the status of the multi-agent banking system.")

        if st.button("🔄 Refresh Status"):
            with st.spinner("Checking system status..."):
                try:
                    response = requests.get(f"{API_BASE_URL}/system-status")
                    response.raise_for_status()
                    status_data = response.json()

                    # Display system status
                    if status_data.get("status") == "operational":
                        st.success("✅ System is operational")
                    else:
                        st.error("❌ System error")
                        if status_data.get("error"):
                            st.error(f"Error: {status_data['error']}")

                    # Display agent status
                    if "agents" in status_data:
                        st.markdown("### 🤖 Agent Status")
                        agents = status_data["agents"]

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            supervisor_status = agents.get("supervisor", "unknown")
                            if supervisor_status == "active":
                                st.success("Supervisor Agent: ✅ Active")
                            else:
                                st.error("Supervisor Agent: ❌ Inactive")

                        with col2:
                            db_status = agents.get("database_agent", "unknown")
                            if db_status == "active":
                                st.success("Database Agent: ✅ Active")
                            else:
                                st.error("Database Agent: ❌ Inactive")

                        with col3:
                            rag_status = agents.get("rag_agent", "unknown")
                            if rag_status == "active":
                                st.success("RAG Agent: ✅ Active")
                            else:
                                st.error("RAG Agent: ❌ Inactive")

                    # Display vector store status
                    if "vector_store" in status_data:
                        st.markdown("### 🗂️ Vector Store Status")
                        vs = status_data["vector_store"]

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Documents Loaded", vs.get("documents_loaded", 0))
                        with col2:
                            st.metric("Chunks Created", vs.get("chunks_created", 0))
                        with col3:
                            vs_ready = vs.get("vector_store_ready", False)
                            status_emoji = "✅" if vs_ready else "❌"
                            st.metric(
                                "Vector Store",
                                f"{status_emoji} {'Ready' if vs_ready else 'Not Ready'}",
                            )

                except requests.exceptions.RequestException as e:
                    st.error(f"❌ Could not connect to API: {str(e)}")
                    st.warning(
                        "Make sure the FastAPI server is running on http://localhost:8000"
                    )

    # Footer with sample queries
    st.markdown("---")
    with st.expander("📝 Sample Queries"):
        st.markdown("### Database Queries (User-specific):")
        st.markdown(
            """
        - What credit card am I eligible for?
        - Show me my recent transactions
        - What is my credit score?
        - What are my account details?
        - Am I eligible for a Platinum card?
        """
        )

        st.markdown("### Knowledge Base Queries (General information):")
        st.markdown(
            """
        - What are the benefits of the Platinum credit card?
        - What are the interest rates for different cards?
        - How do I apply for a credit card?
        - What documents are required for application?
        - What are the foreign transaction fees?
        - How long does approval take?
        - What are the annual fees for each card?
        """
        )

    # API status indicator
    st.sidebar.markdown("---")
    try:
        health_response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if health_response.status_code == 200:
            st.sidebar.success("🟢 API Connected")
        else:
            st.sidebar.error("🔴 API Error")
    except:
        st.sidebar.error("🔴 API Disconnected")
        st.sidebar.warning("Start the FastAPI server:\n`python main.py`")


if __name__ == "__main__":
    main()
