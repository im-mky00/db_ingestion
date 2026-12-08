"""Tests for Settings module."""

from pathlib import Path

import pytest

from config.settings import Settings


class TestSettings:
    """Test Settings configuration."""

    def test_default_settings(self):
        """Test default settings initialization."""
        settings = Settings()

        assert settings.db_host == "localhost"
        assert settings.db_port == 5432
        assert settings.db_name == "csv_ingestion"
        assert settings.batch_size == 1000

    def test_custom_settings(self):
        """Test custom settings initialization."""
        settings = Settings(
            db_host="192.168.1.1",
            db_port=3306,
            table_name="custom_table",
            batch_size=500,
        )

        assert settings.db_host == "192.168.1.1"
        assert settings.db_port == 3306
        assert settings.table_name == "custom_table"
        assert settings.batch_size == 500

    def test_db_connection_string(self):
        """Test database connection string generation."""
        settings = Settings(
            db_host="localhost",
            db_port=5432,
            db_name="mydb",
            db_user="admin",
            db_password="secret",
        )

        expected = "postgresql://admin:secret@localhost:5432/mydb"
        assert settings.db_connection_string == expected

    def test_table_name_normalization(self):
        """Test table name is normalized to lowercase."""
        settings = Settings(table_name="MyTable")
        assert settings.table_name == "mytable"

    def test_invalid_table_name(self):
        """Test that invalid table names raise ValueError."""
        with pytest.raises(ValueError):
            Settings(table_name="invalid-table-name")

    def test_batch_size_validation(self):
        """Test batch size bounds validation."""
        with pytest.raises(ValueError):
            Settings(batch_size=0)

        with pytest.raises(ValueError):
            Settings(batch_size=20000)

    def test_load_from_yaml(self, temp_dir):
        """Test loading settings from YAML file."""
        yaml_content = """
db_host: "db.example.com"
db_port: 5433
db_name: "prod_db"
db_user: "prod_user"
db_password: "prod_pass"
table_name: "products"
batch_size: 500
"""
        yaml_file = temp_dir / "settings.yaml"
        yaml_file.write_text(yaml_content)

        settings = Settings.from_yaml(yaml_file)

        assert settings.db_host == "db.example.com"
        assert settings.db_port == 5433
        assert settings.db_name == "prod_db"
        assert settings.table_name == "products"
        assert settings.batch_size == 500

    def test_load_from_yaml_missing_file(self):
        """Test loading from missing YAML file raises error."""
        with pytest.raises(FileNotFoundError):
            Settings.from_yaml(Path("nonexistent.yaml"))
