"""Test configuration and fixtures."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from config.settings import Settings


@pytest.fixture
def temp_dir():
    """Create temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_csv_file(temp_dir):
    """Create a test CSV file."""
    csv_data = {
        "id": [1, 2, 3, 4, 5],
        "name": ["Alice", "Bob", "Charlie", "David", "Eve"],
        "email": [
            "alice@example.com",
            "bob@example.com",
            "charlie@example.com",
            "david@example.com",
            "eve@example.com",
        ],
        "age": [30, 25, 35, 28, 32],
    }
    df = pd.DataFrame(csv_data)
    csv_path = temp_dir / "test_data.csv"
    df.to_csv(csv_path, index=False)
    return csv_path


@pytest.fixture
def test_settings(temp_dir):
    """Create test settings."""
    return Settings(
        db_host="localhost",
        db_port=5432,
        db_name="test_csv_ingestion",
        db_user="postgres",
        db_password="postgres",
        csv_input_path=str(temp_dir / "test_data.csv"),
        table_name="test_data",
        batch_size=100,
    )


@pytest.fixture
def sample_dataframe():
    """Create sample DataFrame for testing."""
    data = {
        "id": ["1", "2", "3"],
        "name": ["Alice", "Bob", "Charlie"],
        "email": ["alice@test.com", "bob@test.com", "charlie@test.com"],
        "age": ["30", "25", "35"],
    }
    return pd.DataFrame(data)
