// Popup script
const promptInput = document.getElementById("promptInput");
const optimizeBtn = document.getElementById("optimizeBtn");
const clearBtn = document.getElementById("clearBtn");
const copyBtn = document.getElementById("copyBtn");
const resultsContainer = document.getElementById("resultsContainer");
const loadingContainer = document.getElementById("loadingContainer");
const messageContainer = document.getElementById("messageContainer");
const optimizedPrompt = document.getElementById("optimizedPrompt");
const variantsContainer = document.getElementById("variantsContainer");

// Track pending optimization
let pendingOptimizationPopup = false;
let currentVariants = [];
let selectedVariantIndex = 0;

// Load saved prompt from storage
chrome.storage.local.get(["lastPrompt"], (result) => {
  if (result.lastPrompt) {
    promptInput.value = result.lastPrompt;
  }
});

// Save prompt on input
promptInput.addEventListener("input", () => {
  chrome.storage.local.set({ lastPrompt: promptInput.value });
});

// Optimize button
optimizeBtn.addEventListener("click", () => {
  const prompt = promptInput.value.trim();
  if (!prompt) {
    showMessage("Please enter a prompt first", "error");
    return;
  }
  optimizePrompt(prompt);
});

// Clear button
clearBtn.addEventListener("click", () => {
  promptInput.value = "";
  promptInput.focus();
  hideResults();
});

// Copy button
copyBtn.addEventListener("click", () => {
  navigator.clipboard.writeText(optimizedPrompt.value);
  const originalText = copyBtn.innerHTML;
  copyBtn.innerHTML = "✓ Copied!";
  setTimeout(() => {
    copyBtn.innerHTML = originalText;
  }, 2000);
});

// Close button (hide results)
const closeBtn = document.getElementById("closeBtn");
if (closeBtn) {
  closeBtn.addEventListener("click", hideResults);
}

// Main optimization function (simplified)
function optimizePrompt(prompt) {
  if (pendingOptimizationPopup) {
    showMessage("Already optimizing... please wait", "error");
    return;
  }

  pendingOptimizationPopup = true;
  showLoading(true);
  hideResults();

  console.log("Popup: Sending optimization request...");

  // Send to background script and wait for response
  chrome.runtime.sendMessage(
    { action: "optimizePrompt", prompt: prompt },
    (response) => {
      console.log("Popup: Received response from background:", response);
      console.log("Response keys:", Object.keys(response || {}));
      pendingOptimizationPopup = false;
      showLoading(false);

      if (!response) {
        showMessage("No response from background script", "error");
        return;
      }

      if (response.error) {
        console.error("Error in response:", response.error);
        showMessage(`Error: ${response.error}`, "error");
      } else if (response.success) {
        console.log("Success - calling displayResults with:", {
          clarity_score: response.clarity_score,
          token_savings: response.token_savings,
          recommended_llm: response.recommended_llm,
          optimized_prompt: response.optimized_prompt
        });
        displayResults(response);
        showResults();
      } else {
        console.error("Unexpected response format:", response);
        showMessage("Unexpected response format", "error");
      }
    }
  );
}

// Display optimization results
function displayResults(data) {
  console.log("Displaying results:", data);
  
  if (!data) {
    showMessage("No data received", "error");
    return;
  }

  // Update clarity score
  const clarityScore = document.getElementById("clarityScore");
  if (clarityScore && data.clarity_score !== null && data.clarity_score !== undefined) {
    clarityScore.textContent = `${Math.round(data.clarity_score)}/100`;
  } else if (clarityScore) {
    clarityScore.textContent = "—";
  }

  // Update token savings
  const tokenSavings = document.getElementById("tokenSavings");
  if (tokenSavings) {
    if (data.token_savings !== null && data.token_savings !== undefined) {
      const savings = Math.max(0, data.token_savings);
      tokenSavings.textContent = data.token_savings < 0
        ? `+${Math.abs(Math.round(data.token_savings))} tokens`
        : `${Math.round(savings)} tokens`;
    } else {
      tokenSavings.textContent = "—";
    }
  }

  // Update recommended LLM
  const recommendedLLM = document.getElementById("recommendedLLM");
  if (recommendedLLM) {
    recommendedLLM.textContent = data.recommended_llm || "—";
  }

  // Store variants and create buttons
  if (data.optimized && data.optimized.variants) {
    currentVariants = data.optimized.variants;
    selectedVariantIndex = 0;
    createVariantButtons();
    selectVariant(0);
  } else if (data.optimized_prompt) {
    // Fallback for single variant
    if (optimizedPrompt) {
      optimizedPrompt.value = data.optimized_prompt || "";
    }
  }

  console.log("Results updated successfully");
}

function createVariantButtons() {
  if (!variantsContainer) return;
  
  variantsContainer.innerHTML = "";
  
  currentVariants.forEach((variant, index) => {
    const btn = document.createElement("button");
    btn.className = "variant-btn";
    btn.textContent = variant.llm_name;
    btn.onclick = () => selectVariant(index);
    
    if (index === 0) {
      btn.classList.add("active");
    }
    
    variantsContainer.appendChild(btn);
  });
}

function selectVariant(index) {
  if (index < 0 || index >= currentVariants.length) return;
  
  selectedVariantIndex = index;
  const variant = currentVariants[index];
  
  // Update textarea
  if (optimizedPrompt) {
    optimizedPrompt.value = variant.prompt_text || "";
  }
  
  // Update token savings for this variant
  const tokenSavings = document.getElementById("tokenSavings");
  if (tokenSavings && variant.token_savings !== undefined) {
    tokenSavings.textContent = variant.token_savings < 0
      ? `+${Math.abs(Math.round(variant.token_savings))} tokens`
      : `${Math.round(Math.max(0, variant.token_savings))} tokens`;
  }
  
  // Update button states
  const buttons = variantsContainer.querySelectorAll(".variant-btn");
  buttons.forEach((btn, i) => {
    btn.classList.toggle("active", i === index);
  });
  
  console.log("Selected variant:", variant.llm_name);
}

// UI helpers
function showLoading(show) {
  if (loadingContainer) {
    loadingContainer.style.display = show ? "block" : "none";
  }
}

function showResults() {
  showLoading(false);  // Hide loading spinner
  if (resultsContainer) {
    resultsContainer.style.display = "block";
  }
  if (optimizedPrompt) {
    optimizedPrompt.focus();
  }
  console.log("Results container shown");
}

function hideResults() {
  if (resultsContainer) {
    resultsContainer.style.display = "none";
  }
}

function showMessage(message, type) {
  if (!messageContainer) return;
  
  messageContainer.innerHTML = `
    <div style="
      background: ${type === 'error' ? '#ffebee' : '#e8f5e9'};
      border-left: 4px solid ${type === 'error' ? '#f44336' : '#4caf50'};
      color: ${type === 'error' ? '#c62828' : '#2e7d32'};
      padding: 12px;
      border-radius: 4px;
      font-size: 13px;
      margin-bottom: 12px;
    ">
      ${message}
    </div>
  `;
  setTimeout(() => {
    if (messageContainer) {
      messageContainer.innerHTML = "";
    }
  }, 4000);
}
