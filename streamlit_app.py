"""
Streamlit UI for Multi-Agent Banking Assistant
"""

import streamlit as st
import requests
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


def get_database_tables() -> Dict[str, Any]:
    """Get list of all tables in the database"""
    query = """
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public' 
    AND table_type = 'BASE TABLE'
    ORDER BY table_name;
    """
    return call_api("/db-query", {"query": query})


def get_table_data(
    table_name: str, limit: int = 100, offset: int = 0
) -> Dict[str, Any]:
    """Get data from a specific table with pagination"""
    query = f"SELECT * FROM {table_name} ORDER BY id LIMIT {limit} OFFSET {offset};"
    return call_api("/db-query", {"query": query})


def get_table_count(table_name: str) -> Dict[str, Any]:
    """Get total record count for a table"""
    query = f"SELECT COUNT(*) as total FROM {table_name};"
    return call_api("/db-query", {"query": query})


def get_table_columns(table_name: str) -> Dict[str, Any]:
    """Get column information for a table"""
    query = f"""
    SELECT column_name, data_type, is_nullable, column_default
    FROM information_schema.columns 
    WHERE table_name = '{table_name}' 
    AND table_schema = 'public'
    ORDER BY ordinal_position;
    """
    return call_api("/db-query", {"query": query})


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
            "🗄️ Database Tables",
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

    elif app_mode == "🗄️ Database Tables":
        st.header("Database Tables")
        st.markdown("Browse and explore all database tables with their data.")

        # Load available tables
        with st.spinner("Loading database tables..."):
            tables_response = get_database_tables()

        if tables_response.get("success", False) and tables_response.get("results"):
            table_names = [row["table_name"] for row in tables_response["results"]]

            # Table selection
            col1, col2 = st.columns([3, 1])

            with col1:
                selected_table = st.selectbox(
                    "📋 Select a table to view:",
                    [""] + table_names,
                    help="Choose a table to display its data",
                )

            with col2:
                if selected_table:
                    # Get table info
                    count_response = get_table_count(selected_table)
                    if count_response.get("success", False):
                        total_records = count_response["results"][0]["total"]
                        st.metric("Total Records", total_records)

            if selected_table:
                st.markdown(f"### 📊 Table: `{selected_table}`")

                # Show table schema
                with st.expander("🔍 Table Schema", expanded=False):
                    columns_response = get_table_columns(selected_table)
                    if columns_response.get("success", False):
                        columns_df = pd.DataFrame(columns_response["results"])
                        st.dataframe(columns_df, use_container_width=True)

                # Pagination settings
                col1, col2, col3 = st.columns([2, 2, 2])

                with col1:
                    records_per_page = st.selectbox(
                        "Records per page:",
                        [10, 25, 50, 100],
                        index=2,
                        key=f"records_per_page_{selected_table}",
                    )

                with col2:
                    # Calculate total pages
                    count_response = get_table_count(selected_table)
                    if count_response.get("success", False):
                        total_records = count_response["results"][0]["total"]
                        total_pages = max(
                            1,
                            (total_records + records_per_page - 1) // records_per_page,
                        )

                        current_page = st.number_input(
                            "Page:",
                            min_value=1,
                            max_value=total_pages,
                            value=1,
                            key=f"current_page_{selected_table}",
                        )
                    else:
                        current_page = 1
                        total_pages = 1
                        total_records = 0

                with col3:
                    st.write(f"**Page {current_page} of {total_pages}**")

                # Load and display table data
                if st.button("🔄 Load Data", key=f"load_data_{selected_table}"):
                    offset = (current_page - 1) * records_per_page

                    with st.spinner(f"Loading data from {selected_table}..."):
                        data_response = get_table_data(
                            selected_table, records_per_page, offset
                        )

                    if data_response.get("success", False) and data_response.get(
                        "results"
                    ):
                        # Display data in a nice table
                        df = pd.DataFrame(data_response["results"])

                        # Format monetary columns
                        for col in df.columns:
                            if any(
                                word in col.lower()
                                for word in ["amount", "income", "limit", "balance"]
                            ):
                                if df[col].dtype in ["float64", "int64"]:
                                    df[col] = df[col].apply(
                                        lambda x: f"${x:,.2f}" if pd.notna(x) else ""
                                    )

                        st.dataframe(
                            df,
                            use_container_width=True,
                            height=min(400, len(df) * 35 + 38),
                        )

                        # Show record range
                        start_record = offset + 1
                        end_record = min(offset + records_per_page, total_records)
                        st.info(
                            f"📊 Showing records {start_record}-{end_record} of {total_records}"
                        )

                        # Download option
                        if len(df) > 0:
                            csv = df.to_csv(index=False)
                            st.download_button(
                                label="📥 Download as CSV",
                                data=csv,
                                file_name=f"{selected_table}_data.csv",
                                mime="text/csv",
                                key=f"download_{selected_table}",
                            )

                    elif data_response.get("success", False):
                        st.info(f"📭 No data found in table '{selected_table}'")
                    else:
                        st.error(
                            f"❌ Error loading data: {data_response.get('error', 'Unknown error')}"
                        )

                # Quick actions for the table
                st.markdown("---")
                st.markdown("### ⚡ Quick Actions")

                action_col1, action_col2, action_col3 = st.columns(3)

                with action_col1:
                    if st.button("📊 Count Records", key=f"count_{selected_table}"):
                        with st.spinner("Counting records..."):
                            count_resp = get_table_count(selected_table)
                            if count_resp.get("success", False):
                                count = count_resp["results"][0]["total"]
                                st.success(
                                    f"Total records in {selected_table}: **{count:,}**"
                                )

                with action_col2:
                    if selected_table == "users" and st.button(
                        "👑 Top Credit Scores", key="top_credit"
                    ):
                        query = "SELECT name, email, credit_score FROM users ORDER BY credit_score DESC LIMIT 10;"
                        with st.spinner("Getting top credit scores..."):
                            resp = call_api("/db-query", {"query": query})
                            if resp.get("success", False):
                                top_df = pd.DataFrame(resp["results"])
                                st.dataframe(top_df, use_container_width=True)

                with action_col3:
                    if selected_table == "transactions" and st.button(
                        "💰 Recent Transactions", key="recent_trans"
                    ):
                        query = """
                        SELECT t.*, u.name 
                        FROM transactions t 
                        JOIN users u ON t.user_id = u.id 
                        ORDER BY t.transaction_date DESC 
                        LIMIT 10;
                        """
                        with st.spinner("Getting recent transactions..."):
                            resp = call_api("/db-query", {"query": query})
                            if resp.get("success", False):
                                recent_df = pd.DataFrame(resp["results"])
                                # Format amount
                                if "amount" in recent_df.columns:
                                    recent_df["amount"] = recent_df["amount"].apply(
                                        lambda x: f"${x:,.2f}"
                                    )
                                st.dataframe(recent_df, use_container_width=True)

            else:
                st.info("👆 Select a table from the dropdown above to view its data")

        else:
            st.error(
                "❌ Could not load database tables. Make sure the database is connected."
            )
            st.info(
                "Ensure the FastAPI server is running and the database is accessible."
            )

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
    except requests.exceptions.RequestException:
        st.sidebar.error("🔴 API Disconnected")
        st.sidebar.warning("Start the FastAPI server:\n`python main.py`")


if __name__ == "__main__":
    main()
