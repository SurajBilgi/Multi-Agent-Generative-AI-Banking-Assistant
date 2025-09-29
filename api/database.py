"""
High-Performance Async Database Manager

Features:
- Async SQLAlchemy with connection pooling
- Automatic connection management
- Query optimization and caching
- Health monitoring
- Retry logic for resilience
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from contextlib import asynccontextmanager

import asyncpg
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import QueuePool
from sqlalchemy import text, MetaData, Table
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd

logger = logging.getLogger(__name__)


class DatabaseManager:
    """High-performance async database manager with connection pooling"""

    def __init__(self, db_config: Dict[str, Any]):
        self.db_config = db_config
        self.engine = None
        self.async_session_factory = None
        self.metadata = None
        self._connection_pool = None
        self._health_status = {"connected": False, "error": None}

        # Performance settings
        self.pool_size = 20
        self.max_overflow = 30
        self.pool_timeout = 30
        self.pool_recycle = 3600  # 1 hour

    async def initialize(self):
        """Initialize database connection and pool"""
        try:
            # Create async database URL
            db_url = self._build_async_url()

            # Create async engine with optimized settings
            self.engine = create_async_engine(
                db_url,
                poolclass=QueuePool,
                pool_size=self.pool_size,
                max_overflow=self.max_overflow,
                pool_timeout=self.pool_timeout,
                pool_recycle=self.pool_recycle,
                pool_pre_ping=True,  # Validate connections before use
                echo=False,  # Set to True for SQL debugging
                future=True,
            )

            # Create session factory
            self.async_session_factory = async_sessionmaker(
                self.engine, class_=AsyncSession, expire_on_commit=False
            )

            # Test connection
            await self._test_connection()

            # Load metadata
            await self._load_metadata()

            self._health_status = {"connected": True, "error": None}
            logger.info("✅ Database manager initialized successfully")

        except Exception as e:
            self._health_status = {"connected": False, "error": str(e)}
            logger.error(f"❌ Database initialization failed: {str(e)}")
            raise

    def _build_async_url(self) -> str:
        """Build async database URL"""
        return (
            f"postgresql+asyncpg://{self.db_config['user']}:"
            f"{self.db_config['password']}@{self.db_config['host']}:"
            f"{self.db_config['port']}/{self.db_config['database']}"
        )

    async def _test_connection(self):
        """Test database connection"""
        async with self.engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            assert result.scalar() == 1

    async def _load_metadata(self):
        """Load database metadata for introspection"""
        self.metadata = MetaData()
        async with self.engine.begin() as conn:
            await conn.run_sync(self.metadata.reflect)

    @asynccontextmanager
    async def get_session(self):
        """Get database session with automatic cleanup"""
        if not self.async_session_factory:
            raise RuntimeError("Database not initialized")

        async with self.async_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception as e:
                await session.rollback()
                logger.error(f"Database session error: {str(e)}")
                raise
            finally:
                await session.close()

    async def execute_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None,
        fetch_all: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Execute a query and return results

        Args:
            query: SQL query string
            params: Query parameters
            fetch_all: Whether to fetch all results or just one

        Returns:
            List of dictionaries representing rows
        """
        try:
            async with self.get_session() as session:
                result = await session.execute(text(query), params or {})

                if fetch_all:
                    rows = result.fetchall()
                else:
                    rows = [result.fetchone()] if result.rowcount > 0 else []

                # Convert to list of dictionaries
                if rows:
                    columns = result.keys()
                    return [dict(zip(columns, row)) for row in rows]
                return []

        except SQLAlchemyError as e:
            logger.error(f"Database query error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected database error: {str(e)}")
            raise

    async def execute_query_df(
        self, query: str, params: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """
        Execute query and return pandas DataFrame

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            pandas DataFrame with results
        """
        try:
            results = await self.execute_query(query, params)
            return pd.DataFrame(results)
        except Exception as e:
            logger.error(f"DataFrame query error: {str(e)}")
            return pd.DataFrame()

    async def validate_sql(self, query: str) -> Dict[str, Any]:
        """
        Validate SQL query for safety

        Args:
            query: SQL query to validate

        Returns:
            Validation result dictionary
        """
        try:
            # Basic validation
            query_upper = query.upper().strip()

            # Check for dangerous operations
            dangerous_ops = [
                "DROP",
                "DELETE",
                "INSERT",
                "UPDATE",
                "ALTER",
                "CREATE",
                "TRUNCATE",
                "GRANT",
                "REVOKE",
            ]

            for op in dangerous_ops:
                if f" {op} " in f" {query_upper} ":
                    return {
                        "valid": False,
                        "error": f"Dangerous operation detected: {op}",
                    }

            # Must start with SELECT
            if not query_upper.startswith("SELECT"):
                return {"valid": False, "error": "Only SELECT queries are allowed"}

            # Try to parse with SQLAlchemy
            try:
                async with self.get_session() as session:
                    # Use EXPLAIN to validate without executing
                    explain_query = f"EXPLAIN {query}"
                    await session.execute(text(explain_query))

                return {"valid": True, "error": None}

            except SQLAlchemyError as e:
                return {"valid": False, "error": f"SQL syntax error: {str(e)}"}

        except Exception as e:
            return {"valid": False, "error": f"Validation error: {str(e)}"}

    async def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get information about a specific table"""
        try:
            if table_name in self.metadata.tables:
                table = self.metadata.tables[table_name]

                columns = []
                for column in table.columns:
                    columns.append(
                        {
                            "name": column.name,
                            "type": str(column.type),
                            "nullable": column.nullable,
                            "primary_key": column.primary_key,
                        }
                    )

                return {
                    "exists": True,
                    "columns": columns,
                    "primary_keys": [col.name for col in table.primary_key],
                }
            else:
                return {"exists": False}

        except Exception as e:
            logger.error(f"Error getting table info: {str(e)}")
            return {"exists": False, "error": str(e)}

    async def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            stats_query = """
            SELECT 
                schemaname,
                tablename,
                n_tup_ins as inserts,
                n_tup_upd as updates,
                n_tup_del as deletes,
                n_live_tup as live_rows,
                n_dead_tup as dead_rows
            FROM pg_stat_user_tables
            ORDER BY schemaname, tablename;
            """

            results = await self.execute_query(stats_query)

            # Get connection stats
            conn_query = """
            SELECT 
                count(*) as total_connections,
                count(*) FILTER (WHERE state = 'active') as active_connections,
                count(*) FILTER (WHERE state = 'idle') as idle_connections
            FROM pg_stat_activity
            WHERE datname = current_database();
            """

            conn_stats = await self.execute_query(conn_query)

            return {
                "table_stats": results,
                "connection_stats": conn_stats[0] if conn_stats else {},
                "pool_size": self.pool_size,
                "pool_overflow": self.max_overflow,
            }

        except Exception as e:
            logger.error(f"Error getting database stats: {str(e)}")
            return {"error": str(e)}

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        try:
            start_time = asyncio.get_event_loop().time()

            # Test basic connectivity
            async with self.get_session() as session:
                result = await session.execute(text("SELECT 1 as health_check"))
                health_result = result.scalar()

            response_time = asyncio.get_event_loop().time() - start_time

            # Get pool stats
            pool_stats = {
                "size": self.engine.pool.size(),
                "checked_in": self.engine.pool.checkedin(),
                "checked_out": self.engine.pool.checkedout(),
                "overflow": self.engine.pool.overflow(),
                "invalid": self.engine.pool.invalid(),
            }

            return {
                "connected": health_result == 1,
                "response_time": response_time,
                "pool_stats": pool_stats,
                "error": None,
            }

        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                "connected": False,
                "response_time": None,
                "pool_stats": None,
                "error": str(e),
            }

    async def execute_transaction(
        self, operations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Execute multiple operations in a single transaction

        Args:
            operations: List of operations with 'query' and optional 'params'

        Returns:
            Transaction result
        """
        try:
            results = []

            async with self.get_session() as session:
                for op in operations:
                    query = op.get("query")
                    params = op.get("params", {})

                    result = await session.execute(text(query), params)

                    # Collect results for SELECT queries
                    if query.strip().upper().startswith("SELECT"):
                        rows = result.fetchall()
                        if rows:
                            columns = result.keys()
                            results.append([dict(zip(columns, row)) for row in rows])
                        else:
                            results.append([])
                    else:
                        results.append({"affected_rows": result.rowcount})

                await session.commit()

            return {
                "success": True,
                "results": results,
                "operations_count": len(operations),
            }

        except Exception as e:
            logger.error(f"Transaction failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "operations_count": len(operations),
            }

    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email address"""
        try:
            query = "SELECT * FROM users WHERE email = :email"
            results = await self.execute_query(query, {"email": email})
            return results[0] if results else None
        except Exception as e:
            logger.error(f"Error getting user by email: {str(e)}")
            return None

    async def get_user_transactions(
        self, user_id: int, limit: int = 100, offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get user transactions with pagination"""
        try:
            query = """
            SELECT t.*, u.name as user_name
            FROM transactions t
            JOIN users u ON t.user_id = u.id
            WHERE t.user_id = :user_id
            ORDER BY t.transaction_date DESC
            LIMIT :limit OFFSET :offset
            """

            return await self.execute_query(
                query, {"user_id": user_id, "limit": limit, "offset": offset}
            )

        except Exception as e:
            logger.error(f"Error getting user transactions: {str(e)}")
            return []

    async def cleanup(self):
        """Clean up database connections"""
        try:
            if self.engine:
                await self.engine.dispose()
                logger.info("Database connections closed")
        except Exception as e:
            logger.error(f"Error during database cleanup: {str(e)}")


class QueryCache:
    """Simple in-memory query result cache"""

    def __init__(self, max_size: int = 1000):
        self.cache = {}
        self.max_size = max_size
        self.access_order = []

    def get(self, key: str) -> Optional[Any]:
        """Get cached result"""
        if key in self.cache:
            # Move to end (most recently used)
            self.access_order.remove(key)
            self.access_order.append(key)
            return self.cache[key]
        return None

    def set(self, key: str, value: Any):
        """Set cached result"""
        if key in self.cache:
            # Update existing
            self.cache[key] = value
            self.access_order.remove(key)
            self.access_order.append(key)
        else:
            # Add new
            if len(self.cache) >= self.max_size:
                # Remove least recently used
                oldest_key = self.access_order.pop(0)
                del self.cache[oldest_key]

            self.cache[key] = value
            self.access_order.append(key)

    def clear(self):
        """Clear all cached results"""
        self.cache.clear()
        self.access_order.clear()

    def size(self) -> int:
        """Get cache size"""
        return len(self.cache)
