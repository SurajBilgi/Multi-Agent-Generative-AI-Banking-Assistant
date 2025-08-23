"""
Database Agent for handling user eligibility and transaction queries
"""

import re
import psycopg2
import pandas as pd
from typing import Dict, Any, Optional
import sqlparse
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from config import DATABASE_CONFIG, OPENAI_API_KEY, MODEL_CONFIG


class DatabaseAgent:
    """
    Agent responsible for handling database queries and
    user eligibility evaluation
    """

    def __init__(self):
        self.db_config = DATABASE_CONFIG
        self.llm = ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=MODEL_CONFIG["llm_model"],
            temperature=MODEL_CONFIG["temperature"],
            max_tokens=MODEL_CONFIG["max_tokens"],
        )
        self._setup_nl2sql_chain()

    def _setup_nl2sql_chain(self):
        """Setup the Natural Language to SQL conversion chain"""

        nl2sql_prompt = PromptTemplate(
            input_variables=["query", "schema"],
            template="""
            You are an expert SQL query generator for a banking database.
            
            Database Schema:
            - users table: id, name, email, credit_score (300-850), income, 
              employment_status, employment_length_months, spending_pattern
            - transactions table: id, user_id, amount, category, 
              transaction_date, description
            - credit_cards table: id, user_id, card_type, credit_limit, 
              current_balance, issue_date, status
            - user_eligibility view: all user columns plus total_spending, 
              transaction_count, recommended_card
            
            Credit Card Eligibility Rules:
            - Classic: Credit score >= 650, Income >= $25,000
            - Gold: Credit score >= 700, Income >= $50,000
            - Platinum: Credit score >= 750, Income >= $75,000
            - Elite: Credit score >= 780, Income >= $100,000
            
            User Query: {query}
            
            Convert the user's natural language query into a proper 
            PostgreSQL SELECT query.
            
            Rules:
            1. Only SELECT queries (no INSERT, UPDATE, DELETE, etc.)
            2. Use proper table joins when needed
            3. Use user_eligibility view for eligibility questions
            4. Format the query properly with SQL syntax
            5. Match users by name or email when specified
            
            Examples:
            - "What credit card am I eligible for?" -> 
              "SELECT name, recommended_card, credit_score, income 
               FROM user_eligibility WHERE email = 'user@email.com';"
            - "Show users with high credit scores" -> 
              "SELECT * FROM users WHERE credit_score > 750;"
            
            SQL Query:
            """,
        )

        self.nl2sql_chain = LLMChain(llm=self.llm, prompt=nl2sql_prompt, verbose=True)

    def validate_sql(self, query: str) -> Dict[str, Any]:
        """
        Validate SQL query to ensure it's read-only and safe

        Args:
            query (str): SQL query to validate

        Returns:
            Dict containing validation result and message
        """
        try:
            # Parse the SQL query
            parsed = sqlparse.parse(query)

            if not parsed:
                return {"valid": False, "message": "Invalid SQL syntax"}

            # Check for dangerous operations
            dangerous_keywords = [
                "INSERT",
                "UPDATE",
                "DELETE",
                "DROP",
                "CREATE",
                "ALTER",
                "TRUNCATE",
                "GRANT",
                "REVOKE",
                "EXEC",
                "EXECUTE",
            ]

            query_upper = query.upper()
            for keyword in dangerous_keywords:
                if re.search(rf"\b{keyword}\b", query_upper):
                    return {
                        "valid": False,
                        "message": (
                            f"Dangerous operation detected: "
                            f"{keyword}. Only SELECT queries allowed."
                        ),
                    }

            # Check if it starts with SELECT
            if not re.search(r"^\s*SELECT\b", query_upper):
                return {"valid": False, "message": "Only SELECT queries are allowed"}

            return {"valid": True, "message": "Query is valid and safe"}

        except Exception as e:
            return {"valid": False, "message": f"SQL parsing error: {str(e)}"}

    def nl_to_sql(self, nl_query: str, user_context: Optional[Dict] = None) -> str:
        """
        Convert natural language query to SQL

        Args:
            nl_query (str): Natural language query
            user_context (Dict, optional): User context for queries

        Returns:
            str: Generated SQL query
        """
        try:
            # Add user context to the query if available
            if user_context and "email" in user_context:
                nl_query += f" (for user with email: " f"{user_context['email']})"

            result = self.nl2sql_chain.run(
                query=nl_query, schema="Banking database schema"
            )

            # Clean up the result - remove any extra text and extract SQL
            sql_match = re.search(r"(SELECT.*?;)", result, re.DOTALL | re.IGNORECASE)
            if sql_match:
                return sql_match.group(1).strip()
            else:
                # If no semicolon found, try to extract SELECT statement
                sql_match = re.search(r"(SELECT.*)", result, re.DOTALL | re.IGNORECASE)
                if sql_match:
                    sql = sql_match.group(1).strip()
                    if not sql.endswith(";"):
                        sql += ";"
                    return sql
                else:
                    return result.strip()

        except Exception as e:
            raise Exception(f"Error converting NL to SQL: {str(e)}")

    def run_sql(self, query: str) -> pd.DataFrame:
        """
        Execute SQL query against the database

        Args:
            query (str): SQL query to execute

        Returns:
            pd.DataFrame: Query results
        """
        try:
            # Establish database connection
            conn = psycopg2.connect(
                host=self.db_config["host"],
                port=self.db_config["port"],
                database=self.db_config["database"],
                user=self.db_config["user"],
                password=self.db_config["password"],
            )

            # Execute query and get results
            df = pd.read_sql_query(query, conn)
            conn.close()

            return df

        except psycopg2.Error as e:
            raise Exception(f"Database error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error executing query: {str(e)}")

    def process_query(
        self, nl_query: str, user_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Main method to process natural language database queries

        Args:
            nl_query (str): Natural language query
            user_context (Dict, optional): User context for queries

        Returns:
            Dict containing query results and metadata
        """
        try:
            # Step 1: Convert NL to SQL
            sql_query = self.nl_to_sql(nl_query, user_context)

            # Step 2: Validate SQL
            validation = self.validate_sql(sql_query)
            if not validation["valid"]:
                return {
                    "success": False,
                    "error": validation["message"],
                    "sql_query": sql_query,
                }

            # Step 3: Execute SQL
            results_df = self.run_sql(sql_query)

            # Step 4: Format results
            if results_df.empty:
                return {
                    "success": True,
                    "message": "No results found for your query",
                    "sql_query": sql_query,
                    "results": [],
                    "count": 0,
                }

            # Convert DataFrame to list of dictionaries
            results = results_df.to_dict("records")

            return {
                "success": True,
                "message": f"Found {len(results)} result(s)",
                "sql_query": sql_query,
                "results": results,
                "count": len(results),
                "columns": list(results_df.columns),
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "sql_query": (sql_query if "sql_query" in locals() else None),
            }

    def get_user_eligibility(self, user_email: str) -> Dict[str, Any]:
        """
        Get credit card eligibility for a specific user

        Args:
            user_email (str): User's email address

        Returns:
            Dict containing eligibility information
        """
        query = f"""
        SELECT 
            name,
            email,
            credit_score,
            income,
            employment_status,
            spending_pattern,
            recommended_card,
            total_spending,
            transaction_count
        FROM user_eligibility 
        WHERE email = '{user_email}';
        """

        try:
            results_df = self.run_sql(query)

            if results_df.empty:
                return {"success": False, "error": "User not found"}

            user_data = results_df.iloc[0].to_dict()

            # Add detailed eligibility explanation
            explanation = self._generate_eligibility_explanation(user_data)

            return {
                "success": True,
                "user_data": user_data,
                "eligibility_explanation": explanation,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _generate_eligibility_explanation(self, user_data: Dict) -> str:
        """
        Generate detailed explanation for credit card eligibility

        Args:
            user_data (Dict): User's data from database

        Returns:
            str: Detailed eligibility explanation
        """
        credit_score = user_data.get("credit_score", 0)
        income = user_data.get("income", 0)
        recommended_card = user_data.get("recommended_card", "None")

        explanation = (
            f"Based on your credit score of {credit_score} and "
            f"annual income of ${income:,.2f}, "
        )

        if recommended_card == "Elite":
            explanation += (
                "you qualify for our Elite card, which offers "
                "the highest rewards and premium benefits."
            )
        elif recommended_card == "Platinum":
            explanation += (
                "you qualify for our Platinum card, which "
                "offers excellent rewards and travel benefits."
            )
        elif recommended_card == "Gold":
            explanation += (
                "you qualify for our Gold card, which offers "
                "good rewards and additional benefits."
            )
        elif recommended_card == "Classic":
            explanation += (
                "you qualify for our Classic card, which is "
                "perfect for building credit history."
            )
        else:
            explanation += (
                "you do not currently meet the minimum "
                "requirements for our credit cards. Consider "
                "improving your credit score or income and "
                "applying again in the future."
            )

        # Add specific requirements context
        if credit_score < 650:
            explanation += (
                " Note: A credit score of at least 650 is "
                "required for our Classic card."
            )
        if income < 25000:
            explanation += (
                " Note: A minimum annual income of $25,000 is "
                "required for our Classic card."
            )

        return explanation
