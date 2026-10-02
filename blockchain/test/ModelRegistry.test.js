const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("ModelRegistry Smart Contract", function () {
  let modelRegistry;
  let owner;
  let user1;
  let user2;

  const validHash1 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
  const validHash2 = "ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb";
  const invalidHash = "bad_hash_short";

  beforeEach(async function () {
    [owner, user1, user2] = await ethers.getSigners();
    const ModelRegistryFactory = await ethers.getContractFactory("ModelRegistry");
    modelRegistry = await ModelRegistryFactory.deploy();
    await modelRegistry.waitForDeployment();
  });

  describe("Model Registration", function () {
    it("should successfully register a new model with valid SHA-256 hash", async function () {
      const modelId = "bert-base-uncased-v1";
      await expect(modelRegistry.connect(user1).registerModel(modelId, validHash1))
        .to.emit(modelRegistry, "ModelRegistered");

      const model = await modelRegistry.getModel(modelId);
      expect(model.sha256Hash).to.equal(validHash1);
      expect(model.owner).to.equal(user1.address);
      expect(model.version).to.equal(1n);
      expect(model.isRevoked).to.be.false;
      expect(model.exists).to.be.true;
    });

    it("should reject registration with empty modelId", async function () {
      await expect(
        modelRegistry.registerModel("", validHash1)
      ).to.be.revertedWithCustomError(modelRegistry, "EmptyModelId");
    });

    it("should reject registration with invalid hash length (not 64 chars)", async function () {
      await expect(
        modelRegistry.registerModel("gpt2-small", invalidHash)
      ).to.be.revertedWithCustomError(modelRegistry, "InvalidHashLength");
    });

    it("should reject registering an already registered modelId", async function () {
      const modelId = "resnet-50";
      await modelRegistry.connect(user1).registerModel(modelId, validHash1);

      await expect(
        modelRegistry.connect(user2).registerModel(modelId, validHash2)
      ).to.be.revertedWithCustomError(modelRegistry, "ModelAlreadyExists");
    });
  });

  describe("Model Verification", function () {
    const modelId = "vision-transformer-b16";

    beforeEach(async function () {
      await modelRegistry.connect(user1).registerModel(modelId, validHash1);
    });

    it("should return INTEGRITY_VERIFIED (true) for matching candidate hash", async function () {
      const [isValid, reason] = await modelRegistry.verifyModel(modelId, validHash1);
      expect(isValid).to.be.true;
      expect(reason).to.equal("INTEGRITY_VERIFIED");
    });

    it("should return HASH_MISMATCH_TAMPER_DETECTED (false) for tampered hash", async function () {
      const [isValid, reason] = await modelRegistry.verifyModel(modelId, validHash2);
      expect(isValid).to.be.false;
      expect(reason).to.equal("HASH_MISMATCH_TAMPER_DETECTED");
    });

    it("should return MODEL_NOT_FOUND (false) for unregistered model", async function () {
      const [isValid, reason] = await modelRegistry.verifyModel("unknown-model", validHash1);
      expect(isValid).to.be.false;
      expect(reason).to.equal("MODEL_NOT_FOUND");
    });
  });

  describe("Model Updates & Versioning", function () {
    const modelId = "whisper-medium";

    beforeEach(async function () {
      await modelRegistry.connect(user1).registerModel(modelId, validHash1);
    });

    it("should allow owner to update model hash and increment version", async function () {
      await expect(modelRegistry.connect(user1).updateModel(modelId, validHash2))
        .to.emit(modelRegistry, "ModelUpdated");

      const model = await modelRegistry.getModel(modelId);
      expect(model.sha256Hash).to.equal(validHash2);
      expect(model.version).to.equal(2n);

      const [isValid] = await modelRegistry.verifyModel(modelId, validHash2);
      expect(isValid).to.be.true;
    });

    it("should prevent non-owner from updating model", async function () {
      await expect(
        modelRegistry.connect(user2).updateModel(modelId, validHash2)
      ).to.be.revertedWithCustomError(modelRegistry, "UnauthorizedCaller");
    });
  });

  describe("Model Revocation", function () {
    const modelId = "compromised-model-v0";

    beforeEach(async function () {
      await modelRegistry.connect(user1).registerModel(modelId, validHash1);
    });

    it("should allow owner to revoke model and subsequently reject verification", async function () {
      await expect(modelRegistry.connect(user1).revokeModel(modelId))
        .to.emit(modelRegistry, "ModelRevoked");

      const model = await modelRegistry.getModel(modelId);
      expect(model.isRevoked).to.be.true;

      const [isValid, reason] = await modelRegistry.verifyModel(modelId, validHash1);
      expect(isValid).to.be.false;
      expect(reason).to.equal("MODEL_REVOKED");
    });

    it("should prevent updates to a revoked model", async function () {
      await modelRegistry.connect(user1).revokeModel(modelId);

      await expect(
        modelRegistry.connect(user1).updateModel(modelId, validHash2)
      ).to.be.revertedWithCustomError(modelRegistry, "ModelIsRevoked");
    });
  });

  describe("Model Listing & Counts", function () {
    it("should track model counts and IDs accurately", async function () {
      expect(await modelRegistry.getModelCount()).to.equal(0n);

      await modelRegistry.connect(user1).registerModel("model-a", validHash1);
      await modelRegistry.connect(user2).registerModel("model-b", validHash2);

      expect(await modelRegistry.getModelCount()).to.equal(2n);
      const allIds = await modelRegistry.getAllModelIds();
      expect(allIds).to.deep.equal(["model-a", "model-b"]);
    });
  });
});
