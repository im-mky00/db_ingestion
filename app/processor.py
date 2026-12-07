"""CSV Processor - Core business logic for data ingestion."""

import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

from config.settings import Settings
from database.manager import DatabaseManager

logger = logging.getLogger(__name__)


class CSVProcessor:
    """Processes CSV files and ingests data into database."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.db_manager = DatabaseManager(settings.db_connection_string)
        self.logger = logger

    async def process_csv(self, csv_file: Path, table_name: str) -> Dict:
        """Process CSV file and insert data into database.
        
        Args:
            csv_file: Path to CSV file
            table_name: Target table name
            
        Returns:
            Dictionary with ingestion statistics
        """
        try:
            # Read CSV file
            self.logger.info(f"Reading CSV file: {csv_file}")
            df = await self._read_csv_async(csv_file)

            if df.empty:
                self.logger.warning("CSV file is empty")
                return {"status": "failed", "error": "Empty CSV file"}

            self.logger.info(f"Loaded {len(df)} rows from CSV")

            # Validate table exists
            if not self.db_manager.table_exists(table_name):
                raise ValueError(f"Table '{table_name}' does not exist. Run database/init.sql first.")

            # Process and insert data
            total_inserted = 0
            failed_rows = 0

            for i in range(0, len(df), self.settings.batch_size):
                batch_df = df.iloc[i : i + self.settings.batch_size]

                try:
                    rows, columns = self._prepare_batch(batch_df)
                    inserted = self.db_manager.insert_batch(table_name, rows, columns)
                    total_inserted += inserted
                except Exception as e:
                    self.logger.error(f"Batch insertion failed: {e}")
                    failed_rows += len(batch_df)

                # Yield control for async operation
                await asyncio.sleep(0)

            self.logger.info(
                f"Ingestion complete: {total_inserted} rows inserted, {failed_rows} rows failed"
            )

            return {
                "status": "success",
                "total_rows": len(df),
                "inserted": total_inserted,
                "failed": failed_rows,
                "table": table_name,
            }

        except Exception as e:
            self.logger.error(f"CSV processing failed: {e}")
            return {"status": "failed", "error": str(e)}

    async def _read_csv_async(self, csv_file: Path) -> pd.DataFrame:
        """Read CSV file asynchronously."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: pd.read_csv(
                csv_file,
                encoding=self.settings.encoding,
                dtype=str,
                keep_default_na=False,
            ),
        )

    def _prepare_batch(self, df: pd.DataFrame) -> Tuple[List[Tuple], List[str]]:
        """Prepare batch data for database insertion.
        
        Args:
            df: Pandas DataFrame with batch data
            
        Returns:
            Tuple of (rows as list of tuples, column names)
        """
        # Remove empty strings and handle nulls
        df = df.where(pd.notna(df), None)

        # Convert to tuples for psycopg2
        rows = [tuple(row) for row in df.values]
        columns = df.columns.tolist()

        return rows, columns
