"""Tests for CSV Processor module."""

import pandas as pd
import pytest

from app.processor import CSVProcessor


class TestCSVProcessor:
    """Test CSVProcessor functionality."""

    def test_initialization(self, test_settings):
        """Test CSVProcessor initialization."""
        processor = CSVProcessor(test_settings)
        assert processor.settings == test_settings
        assert processor.db_manager is not None

    def test_prepare_batch(self, test_settings, sample_dataframe):
        """Test batch preparation."""
        processor = CSVProcessor(test_settings)
        rows, columns = processor._prepare_batch(sample_dataframe)

        assert len(rows) == 3
        assert columns == ["id", "name", "email", "age"]
        assert rows[0] == ("1", "Alice", "alice@test.com", "30")

    def test_prepare_batch_with_null_values(self, test_settings):
        """Test batch preparation with null values."""
        processor = CSVProcessor(test_settings)

        df = pd.DataFrame(
            {
                "id": ["1", "2", None],
                "name": ["Alice", "", "Charlie"],
                "email": ["alice@test.com", None, "charlie@test.com"],
            }
        )

        rows, columns = processor._prepare_batch(df)

        assert len(rows) == 3
        assert rows[0][0] == "1"
        # Empty strings stay as empty strings in pandas
        assert rows[1][1] == ""
        assert rows[2][1] == "Charlie"

    def test_prepare_batch_empty_dataframe(self, test_settings):
        """Test batch preparation with empty DataFrame."""
        processor = CSVProcessor(test_settings)
        df = pd.DataFrame()

        rows, columns = processor._prepare_batch(df)

        assert len(rows) == 0
        assert len(columns) == 0
