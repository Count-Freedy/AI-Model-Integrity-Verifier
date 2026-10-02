"""
Pydantic Schema Definitions for Gatekeeper API.
"""

from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class TelemetryData(BaseModel):
    """Hashing telemetry details."""
    file_size_bytes: int
    chunks_processed: int
    duration_seconds: float
    throughput_mb_s: float


class ModelRegistrationResponse(BaseModel):
    """Response payload returned when a model is successfully registered on-chain."""
    status: str = Field(default="SUCCESS", description="Operation status")
    message: str = Field(description="Human readable status message")
    model_id: str = Field(description="Unique model identifier")
    sha256_hash: str = Field(description="Registered SHA-256 cryptographic hash")
    transaction_hash: str = Field(description="Ethereum blockchain transaction hash")
    block_number: int = Field(description="Mined block number containing registration")
    contract_address: str = Field(description="ModelRegistry smart contract address")
    registered_by: str = Field(description="Ethereum address of registrar")
    telemetry: TelemetryData = Field(description="Performance and size telemetry")


class SecurityAlertPayload(BaseModel):
    """Critical security telemetry payload generated when model poisoning is detected."""
    severity: str = Field(default="CRITICAL", description="Alert severity level")
    threat_type: str = Field(default="MODEL_POISONING_DETECTED", description="Type of threat identified")
    model_id: str = Field(description="Model identifier")
    computed_candidate_hash: str = Field(description="SHA-256 hash computed from submitted model")
    on_chain_expected_hash: str = Field(description="Authoritative SHA-256 hash stored on blockchain")
    recommendation: str = Field(
        default="HALT_DEPLOYMENT_IMMEDIATELY. Do not load weights into memory or execute inference.",
        description="Recommended defensive response"
    )
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")


class ModelVerificationResponse(BaseModel):
    """Response payload returned when a model integrity check is performed."""
    status: str = Field(description="SUCCESS or VIOLATION")
    is_valid: bool = Field(description="True if model is authenticated; False if tampered")
    model_id: str = Field(description="Model identifier")
    sha256_hash: str = Field(description="Computed candidate hash")
    reason: str = Field(description="Verification reason code")
    version: Optional[int] = Field(default=None, description="Model version on-chain")
    registered_at_timestamp: Optional[int] = Field(default=None, description="Unix timestamp of registration")
    telemetry: TelemetryData = Field(description="Hashing telemetry")
    security_alert: Optional[SecurityAlertPayload] = Field(
        default=None,
        description="Populated only when integrity violation occurs"
    )


class ModelRecordResponse(BaseModel):
    """On-chain model record representation."""
    model_id: str
    sha256_hash: str
    owner: str
    timestamp: int
    version: int
    is_revoked: bool
    exists: bool


class ModelListResponse(BaseModel):
    """List of all registered models."""
    total_count: int
    models: List[str]


class HealthResponse(BaseModel):
    """Service health and blockchain connection status."""
    status: str
    blockchain_connected: bool
    network: str
    chain_id: int
    contract_address: str
    total_registered_models: int
    current_block: int
