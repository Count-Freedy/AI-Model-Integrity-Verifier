# 🛡️ AI Model Integrity Verifier
### *Zero-Trust Web3 & MLOps Cryptographic Security Gateway*

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
[![Web3.py](https://img.shields.io/badge/Web3.py-v6.15+-F16822.svg?style=flat&logo=ethereum&logoColor=white)](https://web3py.readthedocs.io/)
[![Solidity](https://img.shields.io/badge/Solidity-^0.8.20-363636.svg?style=flat&logo=solidity&logoColor=white)](https://soliditylang.org/)
[![Hardhat](https://img.shields.io/badge/Hardhat-v2.22+-FFF100.svg?style=flat&logo=ethereum&logoColor=black)](https://hardhat.org/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## 📑 Table of Contents
1. [Executive Summary & The Problem Statement](#-the-problem-statement)
2. [Why Blockchain? The Web3 + MLOps Paradigm](#-why-blockchain-the-web3--mlops-paradigm)
3. [System Architecture & Data Flow](#-system-architecture--data-flow)
4. [Tech Stack & Technology Roles](#-tech-stack--technology-roles)
5. [Core Components Built](#-core-components-built)
6. [Step-by-Step Installation & Run Guide](#-step-by-step-installation--run-guide)
7. [API Specification & Endpoints](#-api-specification--endpoints)
8. [The Two Execution Paths: Happy Path vs Poisoned Path](#-the-two-execution-paths)
9. [Automated Testing & Verification](#-automated-testing--verification)
10. [Presentation & Viva Cheat Sheet](#-presentation--viva-cheat-sheet)

---

## 🎯 The Problem Statement

In modern Artificial Intelligence and Machine Learning operations (MLOps), training large foundation models (e.g., LLMs, Computer Vision networks, Medical Diagnostics classifiers) costs millions of dollars. Once trained, these models are exported as binary weight checkpoints (`.pt`, `.h5`, `.bin`, `.safetensors`, `.onnx`) and uploaded to artifact registries, cloud storage buckets (S3/GCS), or public hubs (HuggingFace).

### 🚨 The Vulnerability: Neural Backdoors & Model Poisoning
1. **Supply-Chain Tampering:** An adversarial attacker, malicious insider, or compromised S3 bucket can subtly modify a model's weight tensors.
2. **Trojan & Backdoor Injections:** By altering even a **single byte** or a small cluster of floating-point parameters, an attacker can create a hidden trigger (e.g., making a facial recognition model unlock for an attacker's face, or causing an autonomous vehicle model to misclassify stop signs).
3. **The Database Centralization Flaw:** Traditional checksum systems store hashes in standard SQL databases (PostgreSQL/MySQL). If the server or database credentials are compromised, an attacker simply overwrites the database hash to match their poisoned model file.

---

## ⛓️ Why Blockchain? The Web3 + MLOps Paradigm

By pairing MLOps deployment pipelines with a **Decentralized Smart Contract on an Ethereum Blockchain**, we eliminate the single point of failure:

* **Immutability:** Once a model's SHA-256 fingerprint is mined into a blockchain block, it **cannot be edited, deleted, or overwritten** by anyone—not even system administrators.
* **Non-Repudiation & Cryptographic Proof:** Every model registration is signed by an authorized deployer key, establishing an unforgeable chain-of-custody.
* **Zero-Trust Gatekeeper:** Production inference clusters strictly forbid loading weights into GPU RAM unless the pre-load streaming hash matches the on-chain ledger.

---

## 🏗️ System Architecture & Data Flow

```mermaid
flowchart TD
    subgraph CI/CD Training Pipeline
        A[Model Artifacts\n.pt / .h5 / .safetensors] -->|POST /register| B[FastAPI Gatekeeper Service]
    end

    subgraph Security Gateway Layer
        B --> C[Streaming SHA-256 Hasher\n4MB Buffer: O 1 RAM]
        C --> D[Web3.py Client Wrapper]
    end

    subgraph Decentralized Ledger
        D -->|registerModel tx| E[Solidity Smart Contract\nModelRegistry.sol]
        E -->|Immutable Storage| F[(Ethereum State Ledger)]
    end

    subgraph Production Deployment Cluster
        G[Inference Worker / Model Loader] -->|POST /verify| B
        B -->|verifyModel Call| E
        E -->|Authoritative Hash| B
        B -->|Hash Match: 200 OK| H[✅ Permitted: Load into GPU RAM]
        B -->|Mismatch: 403 Forbidden| I[🚨 HALTED: Model Poisoning Alert]
    end
```

---

## 💻 Tech Stack & Technology Roles

| Technology | Purpose & Implementation Details |
| :--- | :--- |
| **Solidity (`^0.8.20`)** | High-performance smart contract (`ModelRegistry.sol`) with custom gas-optimized errors and mapping from `modelId` $\to$ `ModelRecord`. |
| **Hardhat** | Ethereum development toolchain; runs the local EVM node (`chainId: 31337`), executes deployment scripts, and runs contract unit tests. |
| **Python 3.11** | Backend engine leveraging typing, async generators, and high-performance system IO. |
| **FastAPI** | Asynchronous REST API providing OpenAPI documentation (`/docs`), streaming request processing, and security middleware. |
| **Web3.py (`v6.15+`)** | Ethereum Python interface for compiling transactions, gas estimation, contract view calls, and signing transactions. |
| **Hashlib (SHA-256)** | Built-in cryptographic hashing library implemented in continuous 4MB buffer streaming chunks ($O(1)$ memory usage). |
| **Vanilla HTML/CSS/JS** | Cyberpunk glassmorphic Web Dashboard (`frontend/`) featuring drag-and-drop verification and live attack simulation. |

---

## 🧱 Core Components Built

```
AI model Integrity verifier/
├── blockchain/                      # Smart Contract & EVM Toolchain
│   ├── contracts/
│   │   └── ModelRegistry.sol        # Gas-optimized Solidity contract
│   ├── scripts/
│   │   └── deploy.js                # Deployment script & ABI/Address exporter
│   ├── test/
│   │   └── ModelRegistry.test.js    # 12 Hardhat unit tests
│   ├── hardhat.config.js
│   └── package.json
├── backend/                         # FastAPI Gatekeeper Service
│   ├── app/
│   │   ├── main.py                  # API entrypoint, static files, and lifespan
│   │   ├── config.py                # Pydantic BaseSettings environment manager
│   │   ├── core/
│   │   │   ├── hasher.py            # O(1) RAM streaming SHA-256 engine
│   │   │   └── blockchain.py        # Web3.py singleton contract provider
│   │   ├── api/
│   │   │   └── routes.py            # /register, /verify, /health, /models/{id}
│   │   └── schemas/
│   │       └── models.py            # Pydantic validation & SecurityAlertPayload
│   ├── tests/
│   │   ├── test_hasher.py           # Unit tests for hashing math & chunk invariance
│   │   └── test_gatekeeper.py       # Integration tests against live node
│   └── requirements.txt
├── frontend/                        # Interactive Web3 Dashboard UI
│   ├── index.html                   # Semantic HTML5 layout
│   ├── css/style.css                # Dark cyberpunk glassmorphism stylesheet
│   └── js/app.js                    # Web3 polling, streaming uploads, & attack simulator
├── scripts/                         # Automation & Demonstration
│   ├── generate_model.py            # Synthesizes authentic & poisoned weight files
│   └── run_e2e_demo.py              # Automated CLI end-to-end test suite
├── shared/
│   └── contract_data.json           # Auto-exported contract address & ABI
└── README.md
```

---

## ⚡ Step-by-Step Installation & Run Guide

Follow these commands to run the complete system from scratch.

### Step 1: Clone or Navigate to the Workspace
```powershell
cd "AI model Integrity verifier"
```

### Step 2: Launch the Blockchain Node & Deploy Contract
Open **Terminal 1**:
```powershell
cd blockchain
npm install
npx hardhat node
```
*Leave Terminal 1 running. The local Ethereum node will listen on `http://127.0.0.1:8545`.*

In **Terminal 2**, deploy the smart contract to the local node:
```powershell
cd blockchain
npm run deploy:local
```
*(This compiles `ModelRegistry.sol`, deploys it, and exports `shared/contract_data.json`)*

### Step 3: Start the FastAPI Gatekeeper & Web Dashboard
In **Terminal 2** (or a new terminal):
```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
*The service is now LIVE!*
* 🌐 **Interactive Dashboard:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
* 📜 **Swagger REST API Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 📡 API Specification & Endpoints

### 1. `POST /register`
* **Description:** Streams an AI model file in 4MB chunks, computes its SHA-256 hash, and mines a registration transaction on the smart contract.
* **Form Data:**
  * `model_id` *(string)*: Unique identifier (e.g. `llama-3-8b-prod`)
  * `file` *(binary)*: Model checkpoint file (`.pt`, `.h5`, `.safetensors`)
* **Success Response (`200 OK`):**
```json
{
  "status": "SUCCESS",
  "message": "Model 'llama-3-8b-prod' successfully registered on the blockchain.",
  "model_id": "llama-3-8b-prod",
  "sha256_hash": "9393ec7e0b238f7779aeea9f4cf6da3121941c5eea7d49abda23ae113294ce5f",
  "transaction_hash": "0xe491598e6385afb7f1d6339cddc86e19f1ebf98b5c3ebb14616ae910ffc70090",
  "block_number": 5,
  "contract_address": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
  "registered_by": "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266",
  "telemetry": {
    "file_size_bytes": 2621440,
    "chunks_processed": 1,
    "duration_seconds": 0.0071,
    "throughput_mb_s": 351.11
  }
}
```

---

### 2. `POST /verify`
* **Description:** Streams candidate model weights, calculates the hash, queries `verifyModel` on the smart contract, and returns authorization or security violation alerts.
* **Form Data:**
  * `model_id` *(string)*: Model ID
  * `file` *(binary)*: Candidate model file to verify

#### ✅ Scenario A: Authentic Model (`200 OK`)
```json
{
  "status": "SUCCESS",
  "is_valid": true,
  "model_id": "llama-3-8b-prod",
  "sha256_hash": "9393ec7e0b238f7779aeea9f4cf6da3121941c5eea7d49abda23ae113294ce5f",
  "reason": "INTEGRITY_VERIFIED",
  "version": 1,
  "registered_at_timestamp": 1790960913,
  "telemetry": {
    "file_size_bytes": 2621440,
    "chunks_processed": 1,
    "duration_seconds": 0.0081,
    "throughput_mb_s": 308.36
  },
  "security_alert": null
}
```

#### 🚨 Scenario B: Poisoned Model (`403 Forbidden`)
```json
{
  "status": "VIOLATION",
  "is_valid": false,
  "model_id": "llama-3-8b-prod",
  "sha256_hash": "f3df1f19df3795e7e77014bc4ac6bac4680c7726d4ac1be8d62e4dd5447e21b2",
  "reason": "HASH_MISMATCH_TAMPER_DETECTED",
  "version": 1,
  "registered_at_timestamp": 1790960913,
  "telemetry": {
    "file_size_bytes": 2621440,
    "chunks_processed": 1,
    "duration_seconds": 0.0088,
    "throughput_mb_s": 283.9
  },
  "security_alert": {
    "severity": "CRITICAL",
    "threat_type": "MODEL_POISONING_DETECTED",
    "model_id": "llama-3-8b-prod",
    "computed_candidate_hash": "f3df1f19df3795e7e77014bc4ac6bac4680c7726d4ac1be8d62e4dd5447e21b2",
    "on_chain_expected_hash": "9393ec7e0b238f7779aeea9f4cf6da3121941c5eea7d49abda23ae113294ce5f",
    "recommendation": "HALT DEPLOYMENT IMMEDIATELY. Cryptographic hash does not match immutable on-chain record. Potential weight tampering or supply chain compromise.",
    "timestamp": "2026-10-02T17:08:35.890580Z"
  }
}
```

---

### 3. `GET /models/{model_id}`
* **Description:** Retrieves on-chain audit metadata directly from smart contract storage.

### 4. `GET /health`
* **Description:** Checks Ethereum RPC node connectivity, chain ID, block height, and smart contract reachability.

---

## 🔬 The Two Execution Paths

| Feature | The Happy Path (Authentic) | The Poisoned Path (Attacked) |
| :--- | :--- | :--- |
| **Model State** | Authentic unmodified weights | 1-byte perturbation in tensor payload |
| **Candidate Hash** | Matches on-chain hash exactly | Mismatch detected |
| **Gatekeeper Action** | Authorizes model loading | Halts pipeline immediately |
| **HTTP Status Code** | `200 OK` | `403 Forbidden` |
| **UI Banner** | Neon Green `INTEGRITY_VERIFIED` | Neon Red `MODEL_POISONING_DETECTED` |
| **Inference Permitted?** | **YES** (Permitted into GPU RAM) | **NO** (Strictly blocked from memory) |

---

## 🧪 Automated Testing & Verification

### 1. Smart Contract Test Suite (12 Tests)
```powershell
cd blockchain
npx hardhat test
```
*Validates: Registration, hash validation, versioning, owner revocation, unauthorized caller prevention, and event emissions.*

### 2. Python Backend & Hasher Test Suite (7 Tests)
```powershell
cd backend
.\venv\Scripts\pytest -v
```
*Validates: Chunk size invariance, $O(1)$ RAM streaming, FastAPI integration endpoints, and error handling.*

### 3. Automated End-to-End Demonstration Script
```powershell
cd scripts
..\backend\venv\Scripts\python.exe run_e2e_demo.py
```
*Runs the full cycle: Synthesizes authentic & poisoned models, anchors them on-chain, executes Happy Path and Poisoned Path tests, and queries on-chain audit records.*

---

## 🎓 Presentation & Viva Cheat Sheet

Keep these talking points in mind for examiners and reviewers:

1. **"Why not store hashes in a traditional database?"**
   * *Answer:* Databases have centralized root access. An insider or hacker with DB credentials can modify the hash to match their backdoored weights. Blockchains guarantee **immutability and non-repudiation**.
2. **"How does the system handle 50GB models without crashing RAM?"**
   * *Answer:* Our Python engine streams binary chunks in a bounded **4MB buffer** ($O(1)$ memory). The server memory usage remains constant regardless of file size.
3. **"What happens when a model is updated?"**
   * *Answer:* The contract allows the authenticated owner to call `updateModel()` to publish v2, maintaining an auditable on-chain version history.
4. **"What happens if a zero-day vulnerability is found in a deployed model?"**
   * *Answer:* The owner can call `revokeModel()`, which immediately instructs the gatekeeper to reject all verification attempts globally.

---

## 📄 License
This project is open-source software licensed under the [MIT License](LICENSE).
