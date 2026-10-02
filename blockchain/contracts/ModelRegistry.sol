// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title ModelRegistry
 * @dev High-performance, zero-trust cryptographic registry for AI model weight integrity.
 * Serves as an immutable decentralized source of truth to protect MLOps pipelines from model poisoning attacks.
 */
contract ModelRegistry {
    struct ModelRecord {
        string sha256Hash;
        address owner;
        uint256 timestamp;
        uint256 version;
        bool isRevoked;
        bool exists;
    }

    // Mapping from modelId string to its registered record
    mapping(string => ModelRecord) private _models;
    
    // Array of all registered model IDs for discovery
    string[] private _modelIds;

    // Events for real-time MLOps audit trails and security monitoring
    event ModelRegistered(
        string indexed modelIdKey,
        string modelId,
        string sha256Hash,
        address indexed owner,
        uint256 timestamp
    );

    event ModelUpdated(
        string indexed modelIdKey,
        string modelId,
        string newHash,
        address indexed owner,
        uint256 version,
        uint256 timestamp
    );

    event ModelRevoked(
        string indexed modelIdKey,
        string modelId,
        address indexed owner,
        uint256 timestamp
    );

    // Custom errors for gas efficiency
    error ModelAlreadyExists(string modelId);
    error ModelDoesNotExist(string modelId);
    error UnauthorizedCaller(address caller, address owner);
    error InvalidHashLength(uint256 length);
    error EmptyModelId();
    error ModelIsRevoked(string modelId);

    modifier onlyModelOwner(string calldata modelId) {
        if (!_models[modelId].exists) revert ModelDoesNotExist(modelId);
        if (_models[modelId].owner != msg.sender) revert UnauthorizedCaller(msg.sender, _models[modelId].owner);
        _;
    }

    /**
     * @notice Registers a new AI model with its cryptographic SHA-256 hash.
     * @param modelId Unique identifier for the AI model (e.g. "bert-base-uncased-v1").
     * @param sha256Hash The 64-character hexadecimal SHA-256 hash of the model weight file.
     */
    function registerModel(string calldata modelId, string calldata sha256Hash) external {
        if (bytes(modelId).length == 0) revert EmptyModelId();
        if (bytes(sha256Hash).length != 64) revert InvalidHashLength(bytes(sha256Hash).length);
        if (_models[modelId].exists) revert ModelAlreadyExists(modelId);

        _models[modelId] = ModelRecord({
            sha256Hash: sha256Hash,
            owner: msg.sender,
            timestamp: block.timestamp,
            version: 1,
            isRevoked: false,
            exists: true
        });

        _modelIds.push(modelId);

        emit ModelRegistered(modelId, modelId, sha256Hash, msg.sender, block.timestamp);
    }

    /**
     * @notice Updates the cryptographic hash for an existing model (e.g. new checkpoint / weights).
     * @param modelId Identifier of the model to update.
     * @param newHash The new 64-character SHA-256 hash.
     */
    function updateModel(string calldata modelId, string calldata newHash) external onlyModelOwner(modelId) {
        if (bytes(newHash).length != 64) revert InvalidHashLength(bytes(newHash).length);
        
        ModelRecord storage record = _models[modelId];
        if (record.isRevoked) revert ModelIsRevoked(modelId);

        record.sha256Hash = newHash;
        record.timestamp = block.timestamp;
        record.version += 1;

        emit ModelUpdated(modelId, modelId, newHash, msg.sender, record.version, block.timestamp);
    }

    /**
     * @notice Revokes a compromised or decommissioned model to immediately block production inference.
     * @param modelId Identifier of the model to revoke.
     */
    function revokeModel(string calldata modelId) external onlyModelOwner(modelId) {
        ModelRecord storage record = _models[modelId];
        record.isRevoked = true;

        emit ModelRevoked(modelId, modelId, msg.sender, block.timestamp);
    }

    /**
     * @notice Queries model metadata from the immutable ledger.
     * @param modelId Identifier of the model.
     */
    function getModel(string calldata modelId) external view returns (
        string memory sha256Hash,
        address owner,
        uint256 timestamp,
        uint256 version,
        bool isRevoked,
        bool exists
    ) {
        ModelRecord memory record = _models[modelId];
        return (
            record.sha256Hash,
            record.owner,
            record.timestamp,
            record.version,
            record.isRevoked,
            record.exists
        );
    }

    /**
     * @notice Verifies if a given SHA-256 hash matches the authoritative hash stored on-chain.
     * @param modelId Identifier of the model.
     * @param candidateHash The candidate SHA-256 hash computed from local weights.
     * @return isValid True if the hash matches and the model is active; false otherwise.
     * @return reason Human-readable status reason for logging and security telemetry.
     */
    function verifyModel(string calldata modelId, string calldata candidateHash) external view returns (
        bool isValid,
        string memory reason
    ) {
        ModelRecord memory record = _models[modelId];
        if (!record.exists) {
            return (false, "MODEL_NOT_FOUND");
        }
        if (record.isRevoked) {
            return (false, "MODEL_REVOKED");
        }
        if (keccak256(bytes(record.sha256Hash)) == keccak256(bytes(candidateHash))) {
            return (true, "INTEGRITY_VERIFIED");
        } else {
            return (false, "HASH_MISMATCH_TAMPER_DETECTED");
        }
    }

    /**
     * @notice Returns total number of registered models.
     */
    function getModelCount() external view returns (uint256) {
        return _modelIds.length;
    }

    /**
     * @notice Returns all registered model IDs.
     */
    function getAllModelIds() external view returns (string[] memory) {
        return _modelIds;
    }
}
