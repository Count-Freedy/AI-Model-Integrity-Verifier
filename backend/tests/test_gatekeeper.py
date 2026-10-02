"""
Integration tests for the Gatekeeper Service against the live local Ethereum node.
"""

import io
import pytest
from starlette.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client: TestClient):
    """Test health check returns healthy blockchain connection."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert data["blockchain_connected"] is True
    assert data["chain_id"] == 31337
    assert data["contract_address"].startswith("0x")


def test_register_and_verify_cycle(client: TestClient):
    """Test full cycle: Register model -> Verify valid model -> Verify poisoned model."""
    model_id = f"test-resnet50-ci-{client.__hash__()}"
    
    # 1. Prepare authentic file payload
    authentic_payload = b"AUTHENTIC_TENSOR_WEIGHTS_V1" * 1000
    authentic_file = ("model.pt", io.BytesIO(authentic_payload), "application/octet-stream")

    # 2. Register model on-chain
    reg_response = client.post(
        "/register",
        data={"model_id": model_id},
        files={"file": authentic_file},
    )
    assert reg_response.status_code == 200, reg_response.text
    reg_data = reg_response.json()
    assert reg_data["status"] == "SUCCESS"
    assert reg_data["model_id"] == model_id
    assert reg_data["transaction_hash"].startswith("0x")
    assert reg_data["block_number"] > 0

    # 3. Test duplicate registration rejection
    dup_file = ("model.pt", io.BytesIO(authentic_payload), "application/octet-stream")
    dup_response = client.post(
        "/register",
        data={"model_id": model_id},
        files={"file": dup_file},
    )
    assert dup_response.status_code == 409

    # 4. Verify Happy Path: Submit exact same authentic weights
    verify_valid_file = ("model.pt", io.BytesIO(authentic_payload), "application/octet-stream")
    verify_response = client.post(
        "/verify",
        data={"model_id": model_id},
        files={"file": verify_valid_file},
    )
    assert verify_response.status_code == 200, verify_response.text
    verify_data = verify_response.json()
    assert verify_data["status"] == "SUCCESS"
    assert verify_data["is_valid"] is True
    assert verify_data["reason"] == "INTEGRITY_VERIFIED"
    assert verify_data["security_alert"] is None

    # 5. Verify Poisoned Path: Alter single byte in payload
    poisoned_payload = bytearray(authentic_payload)
    poisoned_payload[100] = (poisoned_payload[100] + 1) % 256
    poisoned_file = ("model.pt", io.BytesIO(bytes(poisoned_payload)), "application/octet-stream")

    poisoned_response = client.post(
        "/verify",
        data={"model_id": model_id},
        files={"file": poisoned_file},
    )
    assert poisoned_response.status_code == 403
    poisoned_data = poisoned_response.json()
    assert poisoned_data["status"] == "VIOLATION"
    assert poisoned_data["is_valid"] is False
    assert poisoned_data["reason"] == "HASH_MISMATCH_TAMPER_DETECTED"
    assert poisoned_data["security_alert"] is not None
    assert poisoned_data["security_alert"]["severity"] == "CRITICAL"
    assert poisoned_data["security_alert"]["threat_type"] == "MODEL_POISONING_DETECTED"


def test_verify_unregistered_model(client: TestClient):
    """Test verification of a model that was never registered."""
    file_payload = ("model.pt", io.BytesIO(b"RANDOM_WEIGHTS"), "application/octet-stream")
    response = client.post(
        "/verify",
        data={"model_id": "nonexistent-model-999"},
        files={"file": file_payload},
    )
    assert response.status_code == 404
