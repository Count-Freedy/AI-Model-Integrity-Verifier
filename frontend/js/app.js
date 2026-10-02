/**
 * AI Model Integrity Verifier - Web3 & MLOps Frontend Logic
 */

const API_BASE = window.location.origin;

// State
let selectedVerifyFile = null;
let selectedRegisterFile = null;

document.addEventListener("DOMContentLoaded", () => {
  initTabs();
  initDropzones();
  initForms();
  fetchHealthStatus();
  fetchModelCatalog();

  // Refresh status every 10 seconds
  setInterval(fetchHealthStatus, 10000);
});

/* ==========================================================================
   TAB NAVIGATION
   ========================================================================== */
function initTabs() {
  const tabBtns = document.querySelectorAll(".tab-btn");
  const panels = document.querySelectorAll(".view-panel");

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabBtns.forEach((b) => b.classList.remove("active"));
      panels.forEach((p) => p.classList.remove("active"));

      btn.classList.add("active");
      const targetId = btn.getAttribute("data-target");
      document.getElementById(targetId).classList.add("active");

      if (targetId === "panel-explorer") {
        fetchModelCatalog();
      }
    });
  });
}

/* ==========================================================================
   HEALTH & BLOCKCHAIN NODE MONITOR
   ========================================================================== */
async function fetchHealthStatus() {
  const statusPill = document.getElementById("node-status-pill");
  const blockNumElem = document.getElementById("stat-block-number");
  const modelsCountElem = document.getElementById("stat-total-models");
  const contractAddrElem = document.getElementById("stat-contract-address");

  try {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error("Health check failed");
    const data = await res.json();

    if (data.blockchain_connected) {
      statusPill.innerHTML = `
        <span class="pulse-dot"></span>
        <span>Hardhat Node Connected (Chain ${data.chain_id})</span>
      `;
      if (blockNumElem) blockNumElem.textContent = `#${data.current_block}`;
      if (modelsCountElem) modelsCountElem.textContent = data.total_registered_models;
      if (contractAddrElem) {
        const addr = data.contract_address;
        contractAddrElem.textContent = `${addr.substring(0, 8)}...${addr.substring(addr.length - 6)}`;
        contractAddrElem.title = addr;
      }
    } else {
      throw new Error("Blockchain disconnected");
    }
  } catch (err) {
    statusPill.innerHTML = `
      <span class="pulse-dot error"></span>
      <span>Blockchain Node Disconnected</span>
    `;
  }
}

/* ==========================================================================
   DRAG AND DROP HANDLERS
   ========================================================================== */
function initDropzones() {
  setupDropzone(
    "verify-dropzone",
    "verify-file-input",
    "verify-file-badge",
    (file) => {
      selectedVerifyFile = file;
    }
  );

  setupDropzone(
    "register-dropzone",
    "register-file-input",
    "register-file-badge",
    (file) => {
      selectedRegisterFile = file;
    }
  );
}

function setupDropzone(zoneId, inputId, badgeId, onFileSelected) {
  const dropzone = document.getElementById(zoneId);
  const input = document.getElementById(inputId);
  const badge = document.getElementById(badgeId);

  dropzone.addEventListener("click", () => input.click());

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      handleFileSelection(file, badge, onFileSelected);
    }
  });

  input.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      const file = e.target.files[0];
      handleFileSelection(file, badge, onFileSelected);
    }
  });
}

function handleFileSelection(file, badgeElem, callback) {
  const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
  badgeElem.style.display = "inline-flex";
  badgeElem.innerHTML = `📦 <strong>${file.name}</strong> (${sizeMb} MB)`;
  callback(file);
}

/* ==========================================================================
   FORM SUBMISSIONS (VERIFY & REGISTER)
   ========================================================================== */
function initForms() {
  // 1. Verify Form
  const verifyForm = document.getElementById("verify-form");
  verifyForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const modelIdInput = document.getElementById("verify-model-id");
    const modelId = modelIdInput.value.trim();

    if (!modelId) {
      alert("Please enter a Model ID.");
      return;
    }
    if (!selectedVerifyFile) {
      alert("Please select or drop a model weight file.");
      return;
    }

    const btn = document.getElementById("btn-verify-submit");
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> Verifying Model Against Blockchain...`;

    const resultBox = document.getElementById("verify-result");
    resultBox.classList.remove("active");

    const formData = new FormData();
    formData.append("model_id", modelId);
    formData.append("file", selectedVerifyFile);

    try {
      const response = await fetch(`${API_BASE}/verify`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();
      renderVerificationResult(response.status, data);
    } catch (err) {
      alert(`Verification request failed: ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.innerHTML = originalText;
    }
  });

  // 2. Register Form
  const registerForm = document.getElementById("register-form");
  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const modelIdInput = document.getElementById("register-model-id");
    const modelId = modelIdInput.value.trim();

    if (!modelId) {
      alert("Please enter a unique Model ID.");
      return;
    }
    if (!selectedRegisterFile) {
      alert("Please select or drop a model weight file.");
      return;
    }

    const btn = document.getElementById("btn-register-submit");
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> Mining Immutable Block on-chain...`;

    const resultBox = document.getElementById("register-result");
    resultBox.classList.remove("active");

    const formData = new FormData();
    formData.append("model_id", modelId);
    formData.append("file", selectedRegisterFile);

    try {
      const response = await fetch(`${API_BASE}/register`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();
      renderRegistrationResult(response.status, data);
      fetchHealthStatus();
    } catch (err) {
      alert(`Registration request failed: ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.innerHTML = originalText;
    }
  });
}

/* ==========================================================================
   RENDER VERIFICATION OUTCOMES
   ========================================================================== */
function renderVerificationResult(statusCode, data) {
  const resultContainer = document.getElementById("verify-result");
  resultContainer.classList.add("active");

  if (statusCode === 200 && data.is_valid) {
    // HAPPY PATH
    resultContainer.innerHTML = `
      <div class="alert-banner alert-success">
        <div class="alert-header">
          <span>✅</span>
          <span>INTEGRITY VERIFIED - PERMITTED FOR INFERENCE</span>
        </div>
        <div class="alert-body">
          <p>Cryptographic hash matches immutable blockchain record (Version ${data.version}). Zero weight tampering detected.</p>
          <div class="hash-comparison-box">
            <div class="hash-row">
              <span class="hash-tag">Model Identifier:</span>
              <span class="hash-val">${data.model_id}</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Computed SHA-256:</span>
              <span class="hash-val match">${data.sha256_hash}</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Status Code:</span>
              <span class="hash-val match">200 OK (${data.reason})</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Streaming Speed:</span>
              <span class="hash-val">${data.telemetry.throughput_mb_s} MB/s (${data.telemetry.duration_seconds}s)</span>
            </div>
          </div>
        </div>
      </div>
    `;
  } else if (statusCode === 403 || data.status === "VIOLATION") {
    // POISONED PATH
    const alert = data.security_alert || {};
    resultContainer.innerHTML = `
      <div class="alert-banner alert-danger">
        <div class="alert-header">
          <span>🚨</span>
          <span>SECURITY VIOLATION: MODEL POISONING DETECTED</span>
        </div>
        <div class="alert-body">
          <p><strong>CRITICAL THREAT:</strong> The candidate weights do not match the authoritative blockchain hash. Model loading halted immediately.</p>
          <div class="hash-comparison-box">
            <div class="hash-row">
              <span class="hash-tag">Threat Level:</span>
              <span class="hash-val mismatch">${alert.severity || "CRITICAL"} (${alert.threat_type || "TAMPER_DETECTED"})</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">On-Chain Expected:</span>
              <span class="hash-val match">${alert.on_chain_expected_hash || "UNKNOWN"}</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Computed Candidate:</span>
              <span class="hash-val mismatch">${alert.computed_candidate_hash || data.sha256_hash}</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Defensive Action:</span>
              <span class="hash-val mismatch">${alert.recommendation || "HALT DEPLOYMENT"}</span>
            </div>
          </div>
        </div>
      </div>
    `;
  } else if (statusCode === 404) {
    resultContainer.innerHTML = `
      <div class="alert-banner alert-danger">
        <div class="alert-header">
          <span>⚠️</span>
          <span>MODEL NOT REGISTERED</span>
        </div>
        <div class="alert-body">
          <p>${data.detail || "This model has never been registered on the blockchain registry."}</p>
        </div>
      </div>
    `;
  } else {
    resultContainer.innerHTML = `
      <div class="alert-banner alert-danger">
        <div class="alert-header">
          <span>❌</span>
          <span>VERIFICATION ERROR</span>
        </div>
        <div class="alert-body">
          <p>${data.detail || "An unexpected error occurred during verification."}</p>
        </div>
      </div>
    `;
  }
}

/* ==========================================================================
   RENDER REGISTRATION OUTCOMES
   ========================================================================== */
function renderRegistrationResult(statusCode, data) {
  const resultContainer = document.getElementById("register-result");
  resultContainer.classList.add("active");

  if (statusCode === 200) {
    resultContainer.innerHTML = `
      <div class="alert-banner alert-success">
        <div class="alert-header">
          <span>🚀</span>
          <span>MODEL IMMUTABLY ANCHORED ON BLOCKCHAIN</span>
        </div>
        <div class="alert-body">
          <p>Transaction mined successfully in Block #${data.block_number}.</p>
          <div class="hash-comparison-box">
            <div class="hash-row">
              <span class="hash-tag">Model ID:</span>
              <span class="hash-val">${data.model_id}</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Authoritative SHA-256:</span>
              <span class="hash-val match">${data.sha256_hash}</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Transaction Hash:</span>
              <span class="hash-val">${data.transaction_hash}</span>
            </div>
            <div class="hash-row">
              <span class="hash-tag">Registrar Account:</span>
              <span class="hash-val">${data.registered_by}</span>
            </div>
          </div>
        </div>
      </div>
    `;
  } else {
    resultContainer.innerHTML = `
      <div class="alert-banner alert-danger">
        <div class="alert-header">
          <span>❌</span>
          <span>REGISTRATION REJECTED</span>
        </div>
        <div class="alert-body">
          <p>${data.detail || "Model registration failed."}</p>
        </div>
      </div>
    `;
  }
}

/* ==========================================================================
   ON-CHAIN EXPLORER CATALOG
   ========================================================================== */
async function fetchModelCatalog() {
  const tbody = document.getElementById("models-table-body");
  if (!tbody) return;

  tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 24px;"><span class="spinner"></span> Loading on-chain registry records...</td></tr>`;

  try {
    const listRes = await fetch(`${API_BASE}/models`);
    const listData = await listRes.json();
    const modelIds = listData.models || [];

    if (modelIds.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 24px; color: var(--text-muted);">No models registered on-chain yet.</td></tr>`;
      return;
    }

    const records = await Promise.all(
      modelIds.map(async (id) => {
        try {
          const res = await fetch(`${API_BASE}/models/${encodeURIComponent(id)}`);
          return await res.json();
        } catch {
          return null;
        }
      })
    );

    tbody.innerHTML = records
      .filter((r) => r !== null)
      .map((r) => {
        const dateStr = new Date(r.timestamp * 1000).toLocaleString();
        const shortOwner = `${r.owner.substring(0, 6)}...${r.owner.substring(r.owner.length - 4)}`;
        const shortHash = `${r.sha256_hash.substring(0, 10)}...${r.sha256_hash.substring(r.sha256_hash.length - 8)}`;
        const statusBadge = r.is_revoked
          ? `<span class="badge-tag badge-revoked">Revoked</span>`
          : `<span class="badge-tag badge-active">Active</span>`;

        return `
          <tr>
            <td><strong>${r.model_id}</strong></td>
            <td><code>${shortHash}</code></td>
            <td><code>${shortOwner}</code></td>
            <td>v${r.version} (${dateStr})</td>
            <td>${statusBadge}</td>
          </tr>
        `;
      })
      .join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--accent-rose); padding: 24px;">Failed to load registry catalog: ${err.message}</td></tr>`;
  }
}

/* ==========================================================================
   ATTACK SIMULATOR PLAYGROUND
   ========================================================================== */
window.simulateAttack = async function (attackType) {
  const modelId = "resnet50-production-cluster";
  const statusElem = document.getElementById("sim-status");
  statusElem.innerHTML = `<span class="spinner"></span> Simulating attack and dispatching to gatekeeper...`;

  // Create mock binary payload
  const authenticBytes = new Uint8Array(1024 * 512); // 512KB mock tensor
  for (let i = 0; i < authenticBytes.length; i++) {
    authenticBytes[i] = (i * 31) % 256;
  }

  if (attackType === "register_and_verify") {
    // 1. Register authentic model
    const authBlob = new Blob([authenticBytes], { type: "application/octet-stream" });
    const regForm = new FormData();
    regForm.append("model_id", modelId);
    regForm.append("file", authBlob, "resnet50.pt");

    await fetch(`${API_BASE}/register`, { method: "POST", body: regForm });

    // 2. Poison 1 byte
    const poisonedBytes = new Uint8Array(authenticBytes);
    poisonedBytes[500] = (poisonedBytes[500] ^ 0xff); // Bit flip
    const poisBlob = new Blob([poisonedBytes], { type: "application/octet-stream" });

    const verifyForm = new FormData();
    verifyForm.append("model_id", modelId);
    verifyForm.append("file", poisBlob, "resnet50_tampered.pt");

    const res = await fetch(`${API_BASE}/verify`, { method: "POST", body: verifyForm });
    const data = await res.json();

    statusElem.innerHTML = `
      <div style="margin-top: 16px;">
        <p style="color: var(--accent-rose); font-weight: 700;">🚨 ATTACK INTERCEPTED BY GATEKEEPER (${res.status} FORBIDDEN)</p>
        <p style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 4px;">Poisoned weight file was rejected in O(1) RAM before entering GPU memory.</p>
        <pre style="background: rgba(0,0,0,0.4); padding: 12px; border-radius: 8px; font-size: 0.8rem; margin-top: 8px; color: var(--accent-rose);">${JSON.stringify(data, null, 2)}</pre>
      </div>
    `;
    fetchModelCatalog();
  }
};
