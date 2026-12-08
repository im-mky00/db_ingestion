"""Database initialization and schema management."""

import logging
from pathlib import Path

import psycopg2
from psycopg2 import sql

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and operations."""

    def __init__(self, connection_string: str):
        self.connection_string = connection_string

    def _get_connection(self):
        """Create database connection."""
        try:
            conn = psycopg2.connect(self.connection_string)
            conn.autocommit = False
            return conn
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def execute_script(self, script_path: Path) -> None:
        """Execute SQL script to initialize database."""
        if not script_path.exists():
            raise FileNotFoundError(f"SQL script not found: {script_path}")

        try:
            with open(script_path, "r") as f:
                sql_script = f.read()

            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(sql_script)
            conn.commit()
            logger.info(f"Successfully executed SQL script: {script_path}")
        except psycopg2.Error as e:
            conn.rollback()
            logger.error(f"Database error during script execution: {e}")
            raise
        finally:
            cursor.close()
            conn.close()

    def table_exists(self, table_name: str) -> bool:
        """Check if table exists in database."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables 
                    WHERE table_name = %s
                )
                """,
                (table_name,),
            )
            exists = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            return exists
        except psycopg2.Error as e:
            logger.error(f"Error checking table existence: {e}")
            raise

    def insert_batch(self, table_name: str, rows: list, columns: list) -> int:
        """Insert batch of rows into table.
        
        Args:
            table_name: Target table name
            rows: List of tuples (row data)
            columns: List of column names
            
        Returns:
            Number of rows inserted
        """
        if not rows:
            return 0

        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            placeholders = ",".join(["%s"] * len(columns))
            column_names = ",".join([sql.Identifier(col).as_string(cursor) for col in columns])
            insert_sql = f"INSERT INTO {table_name} ({column_names}) VALUES ({placeholders})"

            cursor.executemany(insert_sql, rows)
            conn.commit()

            affected = cursor.rowcount
            logger.debug(f"Inserted {affected} rows into {table_name}")
            return affected
        except psycopg2.Error as e:
            conn.rollback()
            logger.error(f"Database error during insert: {e}")
            raise
        finally:
            cursor.close()
            conn.close()

    def get_row_count(self, table_name: str) -> int:
        """Get total row count for a table."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            return count
        except psycopg2.Error as e:
            logger.error(f"Error getting row count: {e}")
            raise
