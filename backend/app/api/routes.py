"""
FastAPI Routes for AI Model Integrity Gatekeeper.
Zero-trust endpoints with memory-safe chunked hashing and smart contract verification.
"""

from __future__ import annotations
import logging
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from app.core.hasher import hash_async_stream, DEFAULT_CHUNK_SIZE
from app.core.blockchain import (
    BlockchainService,
    get_blockchain_service,
    ModelAlreadyExistsError,
    ModelNotFoundError,
    BlockchainError,
)
from app.schemas.models import (
    ModelRegistrationResponse,
    ModelVerificationResponse,
    SecurityAlertPayload,
    ModelRecordResponse,
    ModelListResponse,
    HealthResponse,
    TelemetryData,
)

logger = logging.getLogger("model_integrity_verifier")
router = APIRouter()


async def stream_upload_chunks(upload_file: UploadFile, chunk_size: int = DEFAULT_CHUNK_SIZE):
    """Asynchronously yields file chunks from an UploadFile without buffering the whole file in RAM."""
    while True:
        chunk = await upload_file.read(chunk_size)
        if not chunk:
            break
        yield chunk


@router.post(
    "/register",
    response_model=ModelRegistrationResponse,
    summary="Register AI Model on Blockchain Ledger",
    description="Streams the AI model file in 4MB chunks, computes its SHA-256 hash, and writes an immutable record to the Solidity ModelRegistry.",
)
async def register_model(
    model_id: str = Form(..., description="Unique identifier for the AI model"),
    file: UploadFile = File(..., description="AI model weight file (.pt, .h5, .safetensors, .onnx)"),
    blockchain_service: BlockchainService = Depends(get_blockchain_service),
):
    clean_model_id = model_id.strip()
    if not clean_model_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Model ID cannot be empty."
        )

    logger.info(f"Initiating on-chain registration for model '{clean_model_id}' (filename: {file.filename})")

    try:
        # Compute SHA-256 in constant O(1) memory
        hash_result = await hash_async_stream(stream_upload_chunks(file))
        logger.info(
            f"Computed SHA-256 for '{clean_model_id}': {hash_result.sha256_hash} "
            f"({hash_result.file_size_bytes:,} bytes in {hash_result.duration_seconds:.4f}s)"
        )

        # Broadcast registration transaction to local blockchain node
        tx_data = blockchain_service.register_model(
            model_id=clean_model_id,
            sha256_hash=hash_result.sha256_hash,
        )

        return ModelRegistrationResponse(
            status="SUCCESS",
            message=f"Model '{clean_model_id}' successfully registered on the blockchain.",
            model_id=clean_model_id,
            sha256_hash=hash_result.sha256_hash,
            transaction_hash=tx_data["transaction_hash"],
            block_number=tx_data["block_number"],
            contract_address=tx_data["contract_address"],
            registered_by=tx_data["registered_by"],
            telemetry=TelemetryData(
                file_size_bytes=hash_result.file_size_bytes,
                chunks_processed=hash_result.chunks_processed,
                duration_seconds=round(hash_result.duration_seconds, 6),
                throughput_mb_s=round(hash_result.throughput_mb_s, 2),
            ),
        )

    except ModelAlreadyExistsError as e:
        logger.warning(f"Registration rejected: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except BlockchainError as e:
        logger.error(f"Blockchain error during registration: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Blockchain transaction failed: {str(e)}",
        )
    except Exception as e:
        logger.exception(f"Unexpected error registering model '{clean_model_id}': {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error processing model: {str(e)}",
        )


@router.post(
    "/verify",
    response_model=ModelVerificationResponse,
    responses={
        200: {"description": "Model integrity verified. Safe for production loading."},
        403: {"description": "Security Violation: Model hash mismatch or model revoked."},
        404: {"description": "Model ID not found in blockchain registry."},
    },
    summary="Verify Model Integrity Against Blockchain Ledger",
    description="Streams the candidate model weights, computes the SHA-256 hash, and strictly compares it against the authoritative on-chain hash.",
)
async def verify_model(
    model_id: str = Form(..., description="Unique identifier for the AI model"),
    file: UploadFile = File(..., description="Candidate AI model file to verify before deployment"),
    blockchain_service: BlockchainService = Depends(get_blockchain_service),
):
    clean_model_id = model_id.strip()
    if not clean_model_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Model ID cannot be empty."
        )

    logger.info(f"Verifying integrity for model '{clean_model_id}' (filename: {file.filename})")

    # 1. Compute candidate hash in O(1) memory
    hash_result = await hash_async_stream(stream_upload_chunks(file))
    telemetry = TelemetryData(
        file_size_bytes=hash_result.file_size_bytes,
        chunks_processed=hash_result.chunks_processed,
        duration_seconds=round(hash_result.duration_seconds, 6),
        throughput_mb_s=round(hash_result.throughput_mb_s, 2),
    )

    # 2. Query blockchain smart contract
    is_valid, reason, model_record = blockchain_service.verify_model(
        model_id=clean_model_id,
        candidate_hash=hash_result.sha256_hash,
    )

    # 3. Model not registered
    if reason == "MODEL_NOT_FOUND":
        logger.warning(f"Integrity check failed: Model '{clean_model_id}' not found on blockchain.")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model '{clean_model_id}' is not registered on the blockchain registry.",
        )

    # 4. Model revoked
    if reason == "MODEL_REVOKED":
        logger.error(f"CRITICAL: Model '{clean_model_id}' is REVOKED on blockchain ledger.")
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content=ModelVerificationResponse(
                status="VIOLATION",
                is_valid=False,
                model_id=clean_model_id,
                sha256_hash=hash_result.sha256_hash,
                reason="MODEL_REVOKED",
                version=model_record["version"] if model_record else None,
                registered_at_timestamp=model_record["timestamp"] if model_record else None,
                telemetry=telemetry,
                security_alert=SecurityAlertPayload(
                    severity="CRITICAL",
                    threat_type="MODEL_REVOKED_ATTEMPT",
                    model_id=clean_model_id,
                    computed_candidate_hash=hash_result.sha256_hash,
                    on_chain_expected_hash=model_record["sha256_hash"] if model_record else "REVOKED",
                    recommendation="DO NOT LOAD. This model version has been explicitly revoked by the model owner.",
                ),
            ).model_dump(),
        )

    # 5. Tamper / Hash Mismatch Detected
    if not is_valid or reason == "HASH_MISMATCH_TAMPER_DETECTED":
        expected_hash = model_record["sha256_hash"] if model_record else "UNKNOWN"
        logger.critical(
            f"🚨 SECURITY ALERT: Model poisoning detected for '{clean_model_id}'! "
            f"Expected on-chain: {expected_hash}, Computed candidate: {hash_result.sha256_hash}"
        )
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content=ModelVerificationResponse(
                status="VIOLATION",
                is_valid=False,
                model_id=clean_model_id,
                sha256_hash=hash_result.sha256_hash,
                reason="HASH_MISMATCH_TAMPER_DETECTED",
                version=model_record["version"] if model_record else None,
                registered_at_timestamp=model_record["timestamp"] if model_record else None,
                telemetry=telemetry,
                security_alert=SecurityAlertPayload(
                    severity="CRITICAL",
                    threat_type="MODEL_POISONING_DETECTED",
                    model_id=clean_model_id,
                    computed_candidate_hash=hash_result.sha256_hash,
                    on_chain_expected_hash=expected_hash,
                    recommendation="HALT DEPLOYMENT IMMEDIATELY. Cryptographic hash does not match immutable on-chain record. Potential weight tampering or supply chain compromise.",
                ),
            ).model_dump(),
        )

    # 6. Happy Path: Authenticated & Valid
    logger.info(f"✅ Model '{clean_model_id}' passed integrity verification successfully.")
    return ModelVerificationResponse(
        status="SUCCESS",
        is_valid=True,
        model_id=clean_model_id,
        sha256_hash=hash_result.sha256_hash,
        reason="INTEGRITY_VERIFIED",
        version=model_record["version"] if model_record else 1,
        registered_at_timestamp=model_record["timestamp"] if model_record else None,
        telemetry=telemetry,
        security_alert=None,
    )


@router.get(
    "/models/{model_id}",
    response_model=ModelRecordResponse,
    summary="Get Model On-Chain Record",
    description="Fetches registration metadata, owner address, version, and revocation status directly from the smart contract.",
)
async def get_model(
    model_id: str,
    blockchain_service: BlockchainService = Depends(get_blockchain_service),
):
    record = blockchain_service.get_model(model_id)
    if not record["exists"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model '{model_id}' not found on blockchain.",
        )
    return ModelRecordResponse(**record)


@router.get(
    "/models",
    response_model=ModelListResponse,
    summary="List All Registered Models",
    description="Returns a list of all model IDs currently registered on the smart contract.",
)
async def list_models(
    blockchain_service: BlockchainService = Depends(get_blockchain_service),
):
    models = blockchain_service.get_all_models()
    return ModelListResponse(
        total_count=len(models),
        models=models,
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="System Health & Blockchain Connectivity",
    description="Validates local Hardhat RPC connectivity and smart contract accessibility.",
)
async def health_check(
    blockchain_service: BlockchainService = Depends(get_blockchain_service),
):
    is_connected = blockchain_service.is_connected()
    if not is_connected:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "UNHEALTHY",
                "blockchain_connected": False,
                "network": "unknown",
                "chain_id": 0,
                "contract_address": "N/A",
                "total_registered_models": 0,
                "current_block": 0,
            },
        )

    return HealthResponse(
        status="HEALTHY",
        blockchain_connected=True,
        network="localhost",
        chain_id=blockchain_service.get_chain_id(),
        contract_address=blockchain_service.contract_address or "N/A",
        total_registered_models=blockchain_service.get_model_count(),
        current_block=blockchain_service.get_block_number(),
    )
