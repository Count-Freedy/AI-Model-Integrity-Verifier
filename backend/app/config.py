"""
Application Configuration Settings.
Staff-grade configuration using Pydantic BaseSettings.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Global configuration settings."""

    # API Settings
    PROJECT_NAME: str = "AI Model Integrity Verifier"
    API_VERSION: str = "v1"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False
    PORT: int = 8000
    HOST: str = "127.0.0.1"

    # Blockchain Settings
    RPC_URL: str = Field(
        default="http://127.0.0.1:8545",
        description="Ethereum RPC endpoint (Local Hardhat Node)",
    )
    # Default Hardhat account #0 private key for local development
    DEPLOYER_PRIVATE_KEY: str = Field(
        default="0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80",
        description="Private key used for registering models on behalf of MLOps pipelines",
    )
    CONTRACT_DATA_PATH: Path = Field(
        default=Path(__file__).parent / "contract_data.json",
        description="Path to the contract metadata file exported by Hardhat",
    )

    # Chunking / Stream Buffer
    CHUNK_SIZE_BYTES: int = Field(
        default=4 * 1024 * 1024, # 4 MB
        description="Streaming buffer chunk size in bytes",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
