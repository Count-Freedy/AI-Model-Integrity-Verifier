"""
Web3.py Client and ModelRegistry Smart Contract Interface.
Enterprise-grade blockchain integration with connection pooling and typed methods.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Tuple, Dict, Any, List, Optional
from web3 import Web3
from web3.contract import Contract
from web3.exceptions import ContractLogicError, TransactionNotFound

from app.config import settings


class BlockchainError(Exception):
    """Base exception for blockchain interactions."""
    pass


class ContractNotDeployedError(BlockchainError):
    """Raised when contract metadata or deployment is missing."""
    pass


class ModelNotFoundError(BlockchainError):
    """Raised when querying a model that is not registered."""
    pass


class ModelAlreadyExistsError(BlockchainError):
    """Raised when attempting to register a modelId that is already registered."""
    pass


class ModelRevokedError(BlockchainError):
    """Raised when attempting an operation on a revoked model."""
    pass


class BlockchainService:
    """Singleton service for Web3 communication and ModelRegistry contract interaction."""

    _instance: Optional[BlockchainService] = None

    def __init__(self, rpc_url: str = settings.RPC_URL, contract_data_path: Path = settings.CONTRACT_DATA_PATH):
        self.rpc_url = rpc_url
        self.contract_data_path = Path(contract_data_path)
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        self.contract: Optional[Contract] = None
        self.contract_address: Optional[str] = None
        self.abi: Optional[List[Dict[str, Any]]] = None
        self.deployer_account = None

        if settings.DEPLOYER_PRIVATE_KEY:
            self.deployer_account = self.w3.eth.account.from_key(settings.DEPLOYER_PRIVATE_KEY)

        self._load_contract()

    @classmethod
    def get_instance(cls) -> BlockchainService:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load_contract(self) -> None:
        """Loads the compiled contract ABI and deployed address from disk."""
        if not self.contract_data_path.exists():
            # Fallback check in shared directory
            shared_path = self.contract_data_path.parent.parent.parent / "shared" / "contract_data.json"
            if shared_path.exists():
                self.contract_data_path = shared_path
            else:
                raise ContractNotDeployedError(
                    f"Contract metadata file not found at {self.contract_data_path}. Please deploy the contract first."
                )

        with open(self.contract_data_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.contract_address = Web3.to_checksum_address(data["address"])
        self.abi = data["abi"]
        self.contract = self.w3.eth.contract(address=self.contract_address, abi=self.abi)

    def is_connected(self) -> bool:
        """Returns True if the Web3 provider is connected to a live node."""
        try:
            return self.w3.is_connected()
        except Exception:
            return False

    def get_chain_id(self) -> int:
        return self.w3.eth.chain_id

    def get_block_number(self) -> int:
        return self.w3.eth.block_number

    def get_model(self, model_id: str) -> Dict[str, Any]:
        """
        Queries the smart contract for model metadata.
        """
        if not self.contract:
            raise ContractNotDeployedError("Smart contract not initialized.")

        try:
            sha256_hash, owner, timestamp, version, is_revoked, exists = self.contract.functions.getModel(model_id).call()
            return {
                "model_id": model_id,
                "sha256_hash": sha256_hash,
                "owner": owner,
                "timestamp": timestamp,
                "version": version,
                "is_revoked": is_revoked,
                "exists": exists,
            }
        except Exception as e:
            raise BlockchainError(f"Failed to query model {model_id}: {str(e)}") from e

    def verify_model(self, model_id: str, candidate_hash: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Queries the smart contract to verify a candidate SHA-256 hash.

        :return: Tuple of (is_valid, reason, model_record_dict)
        """
        if not self.contract:
            raise ContractNotDeployedError("Smart contract not initialized.")

        try:
            is_valid, reason = self.contract.functions.verifyModel(model_id, candidate_hash).call()
            model_record = None
            if reason != "MODEL_NOT_FOUND":
                model_record = self.get_model(model_id)
            return is_valid, reason, model_record
        except Exception as e:
            raise BlockchainError(f"Failed to verify model {model_id}: {str(e)}") from e

    def register_model(
        self,
        model_id: str,
        sha256_hash: str,
        private_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Signs and broadcasts a transaction to register a model on-chain.
        """
        if not self.contract:
            raise ContractNotDeployedError("Smart contract not initialized.")

        # Check if model already exists
        record = self.get_model(model_id)
        if record["exists"]:
            raise ModelAlreadyExistsError(f"Model '{model_id}' is already registered on the blockchain.")

        account = self.deployer_account
        if private_key:
            account = self.w3.eth.account.from_key(private_key)

        if not account:
            raise BlockchainError("No private key or signer account configured for transaction execution.")

        sender_address = account.address
        nonce = self.w3.eth.get_transaction_count(sender_address)

        # Build transaction
        tx = self.contract.functions.registerModel(model_id, sha256_hash).build_transaction({
            "from": sender_address,
            "nonce": nonce,
            "gas": 300000,
            "gasPrice": self.w3.eth.gas_price,
            "chainId": self.w3.eth.chain_id,
        })

        # Sign and send
        signed_tx = self.w3.eth.account.sign_transaction(tx, private_key=account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)

        # Wait for receipt
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
        formatted_tx_hash = tx_hash.to_0x_hex() if hasattr(tx_hash, "to_0x_hex") else ("0x" + tx_hash.hex().lstrip("0x"))
        if receipt.status != 1:
            raise BlockchainError(f"Transaction failed on-chain. TxHash: {formatted_tx_hash}")

        return {
            "transaction_hash": formatted_tx_hash,
            "block_number": receipt.blockNumber,
            "gas_used": receipt.gasUsed,
            "registered_by": sender_address,
            "contract_address": self.contract_address,
        }

    def get_all_models(self) -> List[str]:
        """Returns list of all model IDs registered on the smart contract."""
        if not self.contract:
            raise ContractNotDeployedError("Smart contract not initialized.")
        return list(self.contract.functions.getAllModelIds().call())

    def get_model_count(self) -> int:
        """Returns total number of registered models."""
        if not self.contract:
            raise ContractNotDeployedError("Smart contract not initialized.")
        return self.contract.functions.getModelCount().call()


def get_blockchain_service() -> BlockchainService:
    """Dependency injection helper for FastAPI."""
    return BlockchainService.get_instance()
