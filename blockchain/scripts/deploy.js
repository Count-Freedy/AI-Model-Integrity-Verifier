const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  console.log("==================================================");
  console.log("🚀 Deploying ModelRegistry Smart Contract...");
  console.log("==================================================");

  const [deployer] = await hre.ethers.getSigners();
  console.log(`📡 Deployer Address: ${deployer.address}`);
  const balance = await hre.ethers.provider.getBalance(deployer.address);
  console.log(`💰 Deployer Balance: ${hre.ethers.formatEther(balance)} ETH`);

  const ModelRegistryFactory = await hre.ethers.getContractFactory("ModelRegistry");
  const modelRegistry = await ModelRegistryFactory.deploy();
  await modelRegistry.waitForDeployment();

  const contractAddress = await modelRegistry.getAddress();
  console.log(`✅ ModelRegistry deployed successfully at: ${contractAddress}`);

  // Fetch artifact containing ABI
  const artifactPath = path.join(__dirname, "../artifacts/contracts/ModelRegistry.sol/ModelRegistry.json");
  const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));

  const contractData = {
    network: hre.network.name,
    chainId: (await hre.ethers.provider.getNetwork()).chainId.toString(),
    address: contractAddress,
    deployer: deployer.address,
    deployedAt: new Date().toISOString(),
    abi: artifact.abi,
  };

  // Ensure target directories exist and write contract data
  const sharedDir = path.join(__dirname, "../../shared");
  const backendAppDir = path.join(__dirname, "../../backend/app");

  if (!fs.existsSync(sharedDir)) {
    fs.mkdirSync(sharedDir, { recursive: true });
  }
  if (!fs.existsSync(backendAppDir)) {
    fs.mkdirSync(backendAppDir, { recursive: true });
  }

  const sharedExportPath = path.join(sharedDir, "contract_data.json");
  const backendExportPath = path.join(backendAppDir, "contract_data.json");

  fs.writeFileSync(sharedExportPath, JSON.stringify(contractData, null, 2));
  fs.writeFileSync(backendExportPath, JSON.stringify(contractData, null, 2));

  console.log(`📝 Contract metadata exported to:`);
  console.log(`   -> ${sharedExportPath}`);
  console.log(`   -> ${backendExportPath}`);
  console.log("==================================================");
}

main().catch((error) => {
  console.error("❌ Deployment failed:", error);
  process.exitCode = 1;
});
