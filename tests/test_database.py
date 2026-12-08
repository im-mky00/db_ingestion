"""Tests for Database Manager module."""

import pytest

from database.manager import DatabaseManager


class TestDatabaseManager:
    """Test DatabaseManager functionality."""

    def test_initialization(self, test_settings):
        """Test DatabaseManager initialization."""
        db_manager = DatabaseManager(test_settings.db_connection_string)
        assert db_manager.connection_string == test_settings.db_connection_string

    def test_connection_string_format(self, test_settings):
        """Test that connection string has correct format."""
        db_manager = DatabaseManager(test_settings.db_connection_string)
        conn_str = db_manager.connection_string

        assert "postgresql://" in conn_str
        assert "localhost" in conn_str
        assert "5432" in conn_str

    def test_insert_batch_empty_rows(self, test_settings):
        """Test insert batch with empty rows."""
        db_manager = DatabaseManager(test_settings.db_connection_string)
        result = db_manager.insert_batch("test_table", [], ["id", "name"])

        assert result == 0
