"""CSV to Database Processor - Main Entry Point."""

import asyncio
import logging
from pathlib import Path

from app.processor import CSVProcessor
from config.settings import Settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    """Main entry point for CSV ingestion."""
    config = Settings.from_yaml(Path("config/settings.yaml"))
    processor = CSVProcessor(config)

    try:
        result = await processor.process_csv(
            csv_file=Path(config.csv_input_path),
            table_name=config.table_name,
        )
        logger.info(f"Ingestion completed: {result}")
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
