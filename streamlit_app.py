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
            "📝 Data Entry",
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

    elif app_mode == "📝 Data Entry":
        st.header("Data Entry & Management")
        st.markdown("Add new customers, update profiles, and manage transaction data.")

        # Sub-tabs for different data entry operations
        tab1, tab2, tab3 = st.tabs(
            ["👤 Add New Customer", "✏️ Update Profile", "💳 Add Transaction"]
        )

        with tab1:
            st.subheader("Add New Customer")

            with st.form("new_customer_form"):
                col1, col2 = st.columns(2)

                with col1:
                    customer_name = st.text_input("Full Name*", placeholder="John Doe")
                    customer_email = st.text_input(
                        "Email Address*", placeholder="john.doe@email.com"
                    )
                    credit_score = st.number_input(
                        "Credit Score*", min_value=300, max_value=850, value=650
                    )
                    annual_income = st.number_input(
                        "Annual Income ($)*", min_value=0.0, value=50000.0, step=1000.0
                    )

                with col2:
                    employment_status = st.selectbox(
                        "Employment Status*",
                        [
                            "full-time",
                            "part-time",
                            "self-employed",
                            "unemployed",
                            "retired",
                        ],
                    )
                    employment_length = st.number_input(
                        "Employment Length (months)", min_value=0, value=24
                    )
                    spending_pattern = st.selectbox(
                        "Spending Pattern", ["low", "moderate", "high"]
                    )

                st.markdown("*Required fields")
                submitted = st.form_submit_button("➕ Add Customer")

                if submitted:
                    if (
                        customer_name
                        and customer_email
                        and credit_score
                        and annual_income
                    ):
                        # Prepare data for API call
                        customer_data = {
                            "name": customer_name,
                            "email": customer_email,
                            "credit_score": credit_score,
                            "income": annual_income,
                            "employment_status": employment_status,
                            "employment_length_months": employment_length,
                            "spending_pattern": spending_pattern,
                        }

                        with st.spinner("Adding new customer..."):
                            try:
                                # Use the secure data management endpoint
                                response = call_api(
                                    "/data-management",
                                    {"operation": "insert_user", "data": customer_data},
                                )

                                if response.get("success"):
                                    st.success(
                                        f"✅ Customer {customer_name} added successfully!"
                                    )
                                    st.balloons()
                                else:
                                    st.error(
                                        f"❌ Error adding customer: {response.get('error', 'Unknown error')}"
                                    )
                            except Exception as e:
                                st.error(f"❌ Error: {str(e)}")
                    else:
                        st.error("❌ Please fill in all required fields")

        with tab2:
            st.subheader("Update Customer Profile")

            # First, let users select a customer to update
            with st.form("select_customer_form"):
                customer_email_update = st.text_input(
                    "Customer Email", placeholder="john.doe@email.com"
                )
                load_customer = st.form_submit_button("🔍 Load Customer Data")

            if load_customer and customer_email_update:
                with st.spinner("Loading customer data..."):
                    query = (
                        f"SELECT * FROM users WHERE email = '{customer_email_update}'"
                    )
                    response = call_api("/db-query", {"query": query})

                    if response.get("success") and response.get("results"):
                        customer_data = response["results"][0]
                        st.success(f"✅ Loaded data for {customer_data['name']}")

                        # Display update form with current data
                        with st.form("update_customer_form"):
                            col1, col2 = st.columns(2)

                            with col1:
                                new_name = st.text_input(
                                    "Full Name", value=customer_data.get("name", "")
                                )
                                new_credit_score = st.number_input(
                                    "Credit Score",
                                    min_value=300,
                                    max_value=850,
                                    value=int(customer_data.get("credit_score", 650)),
                                )
                                new_income = st.number_input(
                                    "Annual Income ($)",
                                    min_value=0.0,
                                    value=float(customer_data.get("income", 50000.0)),
                                    step=1000.0,
                                )

                            with col2:
                                new_employment = st.selectbox(
                                    "Employment Status",
                                    [
                                        "full-time",
                                        "part-time",
                                        "self-employed",
                                        "unemployed",
                                        "retired",
                                    ],
                                    index=[
                                        "full-time",
                                        "part-time",
                                        "self-employed",
                                        "unemployed",
                                        "retired",
                                    ].index(
                                        customer_data.get(
                                            "employment_status", "full-time"
                                        )
                                    ),
                                )
                                new_employment_length = st.number_input(
                                    "Employment Length (months)",
                                    min_value=0,
                                    value=int(
                                        customer_data.get(
                                            "employment_length_months", 24
                                        )
                                    ),
                                )
                                new_spending = st.selectbox(
                                    "Spending Pattern",
                                    ["low", "moderate", "high"],
                                    index=["low", "moderate", "high"].index(
                                        customer_data.get(
                                            "spending_pattern", "moderate"
                                        )
                                    ),
                                )

                            update_submitted = st.form_submit_button(
                                "💾 Update Customer"
                            )

                            if update_submitted:
                                with st.spinner("Updating customer data..."):
                                    update_data = {
                                        "email": customer_email_update,
                                        "name": new_name,
                                        "credit_score": new_credit_score,
                                        "income": new_income,
                                        "employment_status": new_employment,
                                        "employment_length_months": new_employment_length,
                                        "spending_pattern": new_spending,
                                    }

                                    response = call_api(
                                        "/data-management",
                                        {
                                            "operation": "update_user",
                                            "data": update_data,
                                        },
                                    )

                                    if response.get("success"):
                                        st.success(
                                            f"✅ Customer {new_name} updated successfully!"
                                        )
                                        st.balloons()
                                    else:
                                        st.error(
                                            f"❌ Error updating customer: {response.get('error', 'Unknown error')}"
                                        )
                    else:
                        st.error(
                            f"❌ Customer not found with email: {customer_email_update}"
                        )

        with tab3:
            st.subheader("Add New Transaction")

            with st.form("new_transaction_form"):
                col1, col2 = st.columns(2)

                with col1:
                    trans_customer_email = st.text_input(
                        "Customer Email*", placeholder="john.doe@email.com"
                    )
                    trans_amount = st.number_input(
                        "Transaction Amount ($)*",
                        min_value=0.01,
                        value=100.00,
                        step=0.01,
                    )
                    trans_category = st.selectbox(
                        "Category*",
                        [
                            "groceries",
                            "dining",
                            "travel",
                            "gas",
                            "entertainment",
                            "shopping",
                            "utilities",
                            "coffee",
                            "business",
                            "other",
                        ],
                    )

                with col2:
                    trans_description = st.text_area(
                        "Description", placeholder="Coffee at Starbucks"
                    )
                    trans_date = st.date_input("Transaction Date", value=None)

                st.markdown("*Required fields")
                add_transaction = st.form_submit_button("💳 Add Transaction")

                if add_transaction:
                    if trans_customer_email and trans_amount and trans_category:
                        with st.spinner("Adding transaction..."):
                            transaction_data = {
                                "user_email": trans_customer_email,
                                "amount": trans_amount,
                                "category": trans_category,
                                "description": trans_description,
                            }

                            if trans_date:
                                transaction_data["transaction_date"] = str(trans_date)

                            response = call_api(
                                "/data-management",
                                {
                                    "operation": "insert_transaction",
                                    "data": transaction_data,
                                },
                            )

                            if response.get("success"):
                                st.success(f"✅ Transaction added successfully!")
                                st.info(f"💰 ${trans_amount:.2f} - {trans_category}")
                                st.balloons()
                            else:
                                st.error(
                                    f"❌ Error adding transaction: {response.get('error', 'Unknown error')}"
                                )
                    else:
                        st.error("❌ Please fill in all required fields")

        # Quick stats section
        st.markdown("---")
        st.subheader("📊 Quick Database Stats")

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("👥 Total Customers"):
                with st.spinner("Counting customers..."):
                    response = call_api(
                        "/db-query", {"query": "SELECT COUNT(*) as total FROM users"}
                    )
                    if response.get("success") and response.get("results"):
                        total = response["results"][0]["total"]
                        st.metric("Total Customers", total)

        with col2:
            if st.button("💳 Total Transactions"):
                with st.spinner("Counting transactions..."):
                    response = call_api(
                        "/db-query",
                        {"query": "SELECT COUNT(*) as total FROM transactions"},
                    )
                    if response.get("success") and response.get("results"):
                        total = response["results"][0]["total"]
                        st.metric("Total Transactions", total)

        with col3:
            if st.button("💰 Total Transaction Volume"):
                with st.spinner("Calculating volume..."):
                    response = call_api(
                        "/db-query",
                        {"query": "SELECT SUM(amount) as total FROM transactions"},
                    )
                    if response.get("success") and response.get("results"):
                        total = response["results"][0]["total"]
                        if total:
                            st.metric("Total Volume", f"${total:,.2f}")
                        else:
                            st.metric("Total Volume", "$0.00")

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
