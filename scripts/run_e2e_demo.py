"""
End-to-End Demonstration Script for AI Model Integrity Verifier.
Executes both Happy Path (Authentic Model) and Poisoned Path (Tampered Model).
"""

from __future__ import annotations
import sys
import json
import time
import requests
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from generate_model import generate_mock_weights, poison_model

BASE_URL = "http://127.0.0.1:8000"
SAMPLE_DIR = Path(__file__).parent / "../sample_models"


def print_banner(title: str, char: str = "="):
    line = char * 70
    print(f"\n{line}")
    print(f" {title}")
    print(f"{line}")


def run_e2e_demo():
    print_banner("🛡️ AI MODEL INTEGRITY VERIFIER - END-TO-END DEMONSTRATION")
    print(f"Target Gateway URL: {BASE_URL}")
    print(f"Local Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # -------------------------------------------------------------
    # Step 0: Health & Blockchain Connectivity Check
    # -------------------------------------------------------------
    print_banner("STEP 0: Health & Blockchain Node Connectivity Check", "-")
    health_resp = requests.get(f"{BASE_URL}/health")
    if health_resp.status_code != 200:
        print(f"❌ Server health check failed: {health_resp.status_code} - {health_resp.text}")
        sys.exit(1)

    health_data = health_resp.json()
    print("✅ Gateway Service is ONLINE and CONNECTED:")
    print(json.dumps(health_data, indent=2))

    # -------------------------------------------------------------
    # Step 1: Synthesize Authentic Model and Adversarial Poisoned Model
    # -------------------------------------------------------------
    print_banner("STEP 1: Generating Model Weights & Adversarial Variant", "-")
    model_id = f"llama-3-8b-prod-{int(time.time())}"
    authentic_path = SAMPLE_DIR / f"{model_id}.pt"
    poisoned_path = SAMPLE_DIR / f"{model_id}_POISONED.pt"

    print(f"Synthesizing 2.5MB Authentic Model: '{model_id}'...")
    auth_hash = generate_mock_weights(authentic_path, size_mb=2.5, model_architecture="Llama-3-8B-Instruct", seed=999)

    print(f"\nSimulating Supply-Chain Weight Poisoning (Perturbing byte 2048)...")
    pois_hash = poison_model(authentic_path, poisoned_path, byte_offset=2048)

    # -------------------------------------------------------------
    # Step 2: Register Authentic Model on Blockchain (POST /register)
    # -------------------------------------------------------------
    print_banner("STEP 2: Registering Model on Blockchain Ledger (POST /register)", "-")
    print(f"Uploading '{authentic_path.name}' to Gateway...")

    with open(authentic_path, "rb") as f:
        reg_resp = requests.post(
            f"{BASE_URL}/register",
            data={"model_id": model_id},
            files={"file": (authentic_path.name, f, "application/octet-stream")},
        )

    if reg_resp.status_code != 200:
        print(f"❌ Registration failed: {reg_resp.status_code} - {reg_resp.text}")
        sys.exit(1)

    reg_data = reg_resp.json()
    print("✅ Registration Successful! Immutable Record Created:")
    print(f"   Model ID:         {reg_data['model_id']}")
    print(f"   SHA-256 Hash:     {reg_data['sha256_hash']}")
    print(f"   Tx Hash:          {reg_data['transaction_hash']}")
    print(f"   Block Number:     {reg_data['block_number']}")
    print(f"   Contract:         {reg_data['contract_address']}")
    print(f"   Throughput:       {reg_data['telemetry']['throughput_mb_s']} MB/s")

    # -------------------------------------------------------------
    # Step 3: Happy Path Verification (POST /verify with Authentic Model)
    # -------------------------------------------------------------
    print_banner("STEP 3: [HAPPY PATH] Verifying Authentic Model File", "-")
    print(f"Submitting authentic model '{authentic_path.name}' to gatekeeper...")

    with open(authentic_path, "rb") as f:
        verify_resp = requests.post(
            f"{BASE_URL}/verify",
            data={"model_id": model_id},
            files={"file": (authentic_path.name, f, "application/octet-stream")},
        )

    print(f"HTTP Status Code: {verify_resp.status_code}")
    verify_data = verify_resp.json()
    print("Response Payload:")
    print(json.dumps(verify_data, indent=2))

    if verify_resp.status_code == 200 and verify_data.get("is_valid") is True:
        print("\n🎉 [HAPPY PATH PASSED] Model cryptographic integrity verified! Permitted for GPU inference.")
    else:
        print("\n❌ [HAPPY PATH FAILED] Expected 200 OK with is_valid: True.")
        sys.exit(1)

    # -------------------------------------------------------------
    # Step 4: Poisoned Path Verification (POST /verify with Poisoned Model)
    # -------------------------------------------------------------
    print_banner("STEP 4: [POISONED PATH] Verifying Tampered/Poisoned Model File", "-")
    print(f"Submitting poisoned model '{poisoned_path.name}' to gatekeeper...")

    with open(poisoned_path, "rb") as f:
        poisoned_resp = requests.post(
            f"{BASE_URL}/verify",
            data={"model_id": model_id},
            files={"file": (poisoned_path.name, f, "application/octet-stream")},
        )

    print(f"HTTP Status Code: {poisoned_resp.status_code} (Expected: 403 Forbidden)")
    poisoned_data = poisoned_resp.json()
    print("Response Payload (Security Alert):")
    print(json.dumps(poisoned_data, indent=2))

    if poisoned_resp.status_code == 403 and poisoned_data.get("is_valid") is False:
        print("\n🚨 [POISONED PATH PASSED] Gatekeeper successfully BLOCKED compromised model!")
        print(f"   Threat Type:     {poisoned_data['security_alert']['threat_type']}")
        print(f"   Severity:        {poisoned_data['security_alert']['severity']}")
        print(f"   Expected Hash:   {poisoned_data['security_alert']['on_chain_expected_hash']}")
        print(f"   Candidate Hash:  {poisoned_data['security_alert']['computed_candidate_hash']}")
        print(f"   Recommendation:  {poisoned_data['security_alert']['recommendation']}")
    else:
        print("\n❌ [POISONED PATH FAILED] Expected 403 Forbidden with security alert payload.")
        sys.exit(1)

    # -------------------------------------------------------------
    # Step 5: On-Chain Audit Inspection (GET /models/{model_id})
    # -------------------------------------------------------------
    print_banner("STEP 5: Querying On-Chain Metadata (GET /models/{id})", "-")
    audit_resp = requests.get(f"{BASE_URL}/models/{model_id}")
    print(f"HTTP Status Code: {audit_resp.status_code}")
    print(json.dumps(audit_resp.json(), indent=2))

    print_banner("🎯 ALL END-TO-END DEMONSTRATION TESTS COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    run_e2e_demo()
