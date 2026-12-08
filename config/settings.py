"""Settings and Configuration Management."""

from pathlib import Path
from typing import Optional

import yaml
from pydantic import Field, field_validator, ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration from YAML or environment."""

    model_config = ConfigDict(env_prefix="")

    # Database Configuration
    db_host: str = Field(default="localhost")
    db_port: int = Field(default=5432)
    db_name: str = Field(default="csv_ingestion")
    db_user: str = Field(default="postgres")
    db_password: str = Field(default="")

    # CSV Configuration
    csv_input_path: str = Field(default="data/input/data.csv")
    table_name: str = Field(default="data")
    batch_size: int = Field(default=1000, ge=1, le=10000)
    encoding: str = Field(default="utf-8")

    # Logging
    log_level: str = Field(default="INFO")
    log_file: Optional[Path] = Field(default=None)

    @property
    def db_connection_string(self) -> str:
        """Generate PostgreSQL connection string."""
        return (
            f"postgresql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @field_validator("table_name")
    @classmethod
    def validate_table_name(cls, v):
        """Ensure table name is valid SQL identifier."""
        if not v.isidentifier():
            raise ValueError("Table name must be valid SQL identifier")
        return v.lower()

    @classmethod
    def from_yaml(cls, path: Path) -> "Settings":
        """Load configuration from YAML file."""
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")

        with open(path, "r") as f:
            config_dict = yaml.safe_load(f)

        return cls(**config_dict)
