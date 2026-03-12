// ChatGPT Content Script - DISABLED
// Extension now works only via popup interface
// To re-enable ChatGPT integration, uncomment the code below

console.log("Prompt Compiler Extension loaded (popup mode only)");

// Listen for results from background script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "optimizationResult") {
    pendingOptimization = false;
    
    // Close loading modal
    const modal = document.getElementById("prompt-compiler-loading-modal");
    if (modal) modal.remove();

    // Re-enable button
    const btn = document.getElementById("prompt-compiler-optimize-btn");
    if (btn) {
      btn.innerHTML = "✨ Optimize";
      btn.disabled = false;
    }

    // Handle result
    if (request.result.error) {
      showOptimizationError(request.result.error);
    } else if (request.result.success) {
      const textarea = document.querySelector("textarea");
      showOptimizationModal(request.result, textarea);
    } else {
      showOptimizationError("Unexpected response format");
    }
  }
});

// Create and inject the optimizer panel
function injectOptimizerUI() {
  // Check if already injected
  if (document.getElementById("prompt-compiler-container")) {
    return;
  }

  // Wait for textarea to be ready
  const checkForTextarea = setInterval(() => {
    // Multiple attempts to find the MAIN ChatGPT input textarea
    // (not search boxes or other incidental textareas)
    
    // Strategy 1: Find textarea in the message input area (usually has rows attribute)
    let textarea = document.querySelector("textarea[rows][placeholder]");
    
    // Strategy 2: Find by class patterns ChatGPT uses
    if (!textarea) {
      textarea = document.querySelector("[contenteditable='true'][aria-label*='message'], [contenteditable='true'][aria-label*='Message']");
    }
    
    // Strategy 3: Find textarea that's visible and in the main message area
    if (!textarea) {
      const allTextareas = document.querySelectorAll("textarea");
      for (let ta of allTextareas) {
        const style = window.getComputedStyle(ta);
        // Check if textarea is visible and has reasonable size
        if (style.display !== "none" && style.visibility !== "hidden") {
          const rect = ta.getBoundingClientRect();
          if (rect.height > 50) { // Main input is usually larger
            textarea = ta;
            break;
          }
        }
      }
    }
    
    // Strategy 4: Find contenteditable div - newer ChatGPT versions
    if (!textarea) {
      const editableDivs = document.querySelectorAll("[contenteditable='true']");
      for (let div of editableDivs) {
        const style = window.getComputedStyle(div);
        if (style.display !== "none" && style.visibility !== "hidden") {
          const rect = div.getBoundingClientRect();
          // Look for element in lower part of screen (message input area)
          if (rect.height > 40 && rect.top > window.innerHeight - 300) {
            textarea = div;
            break;
          }
        }
      }
    }
    
    if (textarea) {
      clearInterval(checkForTextarea);
      if (textarea.tagName.toLowerCase() === "textarea") {
        attachOptimizerButton(textarea);
      } else {
        attachOptimizerButtonToDiv(textarea);
      }
    }
  }, 500);
}

function attachOptimizerButtonToDiv(editableDiv) {
  // For newer ChatGPT with contenteditable divs
  const parent = editableDiv.parentElement;
  
  // Create button container
  const buttonContainer = document.createElement("div");
  buttonContainer.id = "prompt-compiler-button-container";
  buttonContainer.style.cssText = `
    position: absolute;
    bottom: 10px;
    right: 55px;
    z-index: 9999;
  `;

  // Create optimize button
  const optimizeBtn = document.createElement("button");
  optimizeBtn.innerHTML = "✨ Optimize";
  optimizeBtn.id = "prompt-compiler-optimize-btn";
  optimizeBtn.style.cssText = `
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border: none;
    padding: 8px 12px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: bold;
    font-size: 12px;
    margin-right: 8px;
    transition: all 0.3s ease;
  `;

  optimizeBtn.onmouseover = () => {
    optimizeBtn.style.transform = "scale(1.05)";
    optimizeBtn.style.boxShadow = "0 4px 12px rgba(102, 126, 234, 0.4)";
  };

  optimizeBtn.onmouseout = () => {
    optimizeBtn.style.transform = "scale(1)";
    optimizeBtn.style.boxShadow = "none";
  };

  optimizeBtn.onclick = () => optimizeCurrentPromptFromDiv(editableDiv);

  buttonContainer.appendChild(optimizeBtn);
  parent.style.position = "relative";
  parent.appendChild(buttonContainer);
}

function attachOptimizerButton(textarea) {
  // Create button container
  const buttonContainer = document.createElement("div");
  buttonContainer.id = "prompt-compiler-button-container";
  buttonContainer.style.cssText = `
    position: absolute;
    bottom: 0;
    right: 45px;
    z-index: 9999;
  `;

  // Create optimize button
  const optimizeBtn = document.createElement("button");
  optimizeBtn.innerHTML = "✨ Optimize";
  optimizeBtn.id = "prompt-compiler-optimize-btn";
  optimizeBtn.style.cssText = `
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border: none;
    padding: 8px 12px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: bold;
    font-size: 12px;
    margin-right: 8px;
    transition: all 0.3s ease;
  `;

  optimizeBtn.onmouseover = () => {
    optimizeBtn.style.transform = "scale(1.05)";
    optimizeBtn.style.boxShadow = "0 4px 12px rgba(102, 126, 234, 0.4)";
  };

  optimizeBtn.onmouseout = () => {
    optimizeBtn.style.transform = "scale(1)";
    optimizeBtn.style.boxShadow = "none";
  };

  optimizeBtn.onclick = () => optimizeCurrentPrompt(textarea);

  buttonContainer.appendChild(optimizeBtn);
  textarea.parentElement.style.position = "relative";
  textarea.parentElement.appendChild(buttonContainer);
}

function optimizeCurrentPrompt(textarea) {
  let prompt = "";
  
  // Handle both textarea and contenteditable div
  if (textarea.tagName && textarea.tagName.toLowerCase() === "textarea") {
    prompt = textarea.value ? textarea.value.trim() : "";
  } else {
    // contenteditable div or other element
    prompt = textarea.innerText ? textarea.innerText.trim() : "";
    if (!prompt && textarea.textContent) {
      prompt = textarea.textContent.trim();
    }
  }

  console.log("Optimize clicked - input type:", textarea.tagName, "prompt length:", prompt.length);

  if (!prompt || prompt.length === 0) {
    showOptimizationError("Input field is empty. Please type a prompt first.");
    return;
  }

  if (pendingOptimization) {
    alert("Already optimizing... please wait");
    return;
  }

  startOptimization(prompt);
}

function optimizeCurrentPromptFromDiv(editableDiv) {
  // Get text from contenteditable div
  let prompt = editableDiv.innerText ? editableDiv.innerText.trim() : "";
  
  if (!prompt && editableDiv.textContent) {
    prompt = editableDiv.textContent.trim();
  }

  console.log("Optimize from div clicked - prompt length:", prompt.length);

  if (!prompt || prompt.length === 0) {
    showOptimizationError("Input field is empty. Please type a prompt first.");
    return;
  }

  if (pendingOptimization) {
    alert("Already optimizing... please wait");
    return;
  }

  startOptimization(prompt);
}

function startOptimization(prompt) {
  if (pendingOptimization) {
    alert("Already optimizing... please wait");
    return;
  }

  pendingOptimization = true;

  // Show loading modal immediately
  showLoadingModal();

  // Show loading state on button
  const btn = document.getElementById("prompt-compiler-optimize-btn");
  const originalText = btn.innerHTML;
  btn.innerHTML = "⏳ Optimizing...";
  btn.disabled = true;

  // Send to background script (don't use callback)
  try {
    chrome.runtime.sendMessage(
      { action: "optimizePrompt", prompt: prompt },
      (immediate_response) => {
        // Just acknowledges that the message was received
        console.log("Optimization started:", immediate_response);
      }
    );
  } catch (error) {
    pendingOptimization = false;
    const modal = document.getElementById("prompt-compiler-loading-modal");
    if (modal) modal.remove();
    btn.innerHTML = originalText;
    btn.disabled = false;
    showOptimizationError("Failed to start optimization: " + error.message);
  }
}

function showLoadingModal() {
  // Remove if already exists
  const existing = document.getElementById("prompt-compiler-loading-modal");
  if (existing) existing.remove();

  const overlay = document.createElement("div");
  overlay.id = "prompt-compiler-loading-modal";
  overlay.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.7);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 99999;
  `;

  const modal = document.createElement("div");
  modal.style.cssText = `
    background: white;
    border-radius: 12px;
    padding: 40px;
    text-align: center;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
    min-width: 320px;
  `;

  modal.innerHTML = `
    <div style="margin-bottom: 20px;">
      <div style="font-size: 48px; margin-bottom: 16px; animation: spin 2s linear infinite;">⏳</div>
      <h2 style="margin: 0 0 12px 0; color: #333; font-size: 20px;">Optimizing your prompt...</h2>
      <p style="margin: 0; color: #666; font-size: 14px;">
        First request loads AI models (20-30 seconds).<br/>
        Subsequent requests are instant! ⚡
      </p>
    </div>
    <div style="background: #f5f5f5; padding: 12px; border-radius: 8px; margin-top: 16px;">
      <p style="margin: 0; color: #999; font-size: 12px;">Please wait patiently...</p>
    </div>
  `;

  overlay.appendChild(modal);
  document.body.appendChild(overlay);

  // Add spinner animation
  const style = document.createElement("style");
  style.textContent = `
    @keyframes spin {
      0% { transform: rotate(0deg); }
      100% { transform: rotate(360deg); }
    }
  `;
  document.head.appendChild(style);
}

function showOptimizationModal(data, textarea) {
  // Remove existing modal if any
  const existing = document.getElementById("prompt-compiler-modal");
  if (existing) {
    existing.remove();
  }

  // Create modal overlay
  const overlay = document.createElement("div");
  overlay.id = "prompt-compiler-modal";
  overlay.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.7);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 99999;
  `;

  // Create modal content
  const modal = document.createElement("div");
  modal.style.cssText = `
    background: white;
    border-radius: 12px;
    padding: 24px;
    max-width: 800px;
    width: 90%;
    max-height: 80vh;
    overflow-y: auto;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  `;

  // Calculate token savings
  const tokenSavings = Math.max(0, data.token_savings);
  const savingsPercent = data.token_savings < 0 
    ? `+${Math.abs(data.token_savings)} tokens (more detailed)`
    : `${tokenSavings} tokens saved`;

  modal.innerHTML = `
    <div style="margin-bottom: 20px;">
      <h2 style="margin: 0 0 12px 0; color: #333;">✨ Prompt Optimization Results</h2>
      <p style="margin: 0; color: #666; font-size: 14px;">Your prompt has been analyzed and optimized</p>
    </div>

    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
      <div style="background: #f5f5f5; padding: 12px; border-radius: 8px;">
        <div style="font-size: 12px; color: #666; margin-bottom: 4px;">📊 Quality Score</div>
        <div style="font-size: 24px; font-weight: bold; color: #667eea;">${data.clarity_score.toFixed(0)}/100</div>
      </div>
      <div style="background: #f5f5f5; padding: 12px; border-radius: 8px;">
        <div style="font-size: 12px; color: #666; margin-bottom: 4px;">💾 Token Savings</div>
        <div style="font-size: 24px; font-weight: bold; color: #10b981;">${savingsPercent}</div>
      </div>
    </div>

    <div style="margin-bottom: 20px;">
      <h3 style="margin: 0 0 8px 0; color: #333; font-size: 14px;">📌 Original Prompt</h3>
      <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 12px; border-radius: 4px; font-size: 14px; color: #333; word-break: break-word;">
        ${escapeHtml(data.original_prompt)}
      </div>
    </div>

    <div style="margin-bottom: 20px;">
      <h3 style="margin: 0 0 8px 0; color: #333; font-size: 14px;">✅ Optimized Prompt</h3>
      <div style="background: #d4edda; border-left: 4px solid #28a745; padding: 12px; border-radius: 4px; font-size: 14px; color: #333; word-break: break-word;">
        ${escapeHtml(data.optimized_prompt)}
      </div>
    </div>

    ${data.issues.length > 0 ? `
      <div style="margin-bottom: 20px;">
        <h3 style="margin: 0 0 8px 0; color: #333; font-size: 14px;">⚠️ Issues Found</h3>
        <ul style="margin: 0; padding-left: 20px; font-size: 13px; color: #666;">
          ${data.issues.map(issue => `<li>${escapeHtml(issue)}</li>`).join("")}
        </ul>
      </div>
    ` : ""}

    <div style="display: flex; gap: 12px; margin-top: 20px;">
      <button id="use-optimized-btn" style="
        background: #667eea;
        color: white;
        border: none;
        padding: 10px 16px;
        border-radius: 6px;
        cursor: pointer;
        font-weight: bold;
        flex: 1;
      ">Use Optimized Prompt</button>
      <button id="copy-optimized-btn" style="
        background: #10b981;
        color: white;
        border: none;
        padding: 10px 16px;
        border-radius: 6px;
        cursor: pointer;
        font-weight: bold;
        flex: 1;
      ">Copy to Clipboard</button>
      <button id="close-modal-btn" style="
        background: #e5e7eb;
        color: #333;
        border: none;
        padding: 10px 16px;
        border-radius: 6px;
        cursor: pointer;
        font-weight: bold;
      ">Close</button>
    </div>
  `;

  overlay.appendChild(modal);
  document.body.appendChild(overlay);

  // Add event listeners
  document.getElementById("use-optimized-btn").onclick = () => {
    textarea.value = data.optimized_prompt;
    textarea.focus();
    overlay.remove();
    // Trigger input event for ChatGPT to detect change
    textarea.dispatchEvent(new Event("input", { bubbles: true }));
  };

  document.getElementById("copy-optimized-btn").onclick = () => {
    navigator.clipboard.writeText(data.optimized_prompt);
    const btn = document.getElementById("copy-optimized-btn");
    const originalText = btn.innerHTML;
    btn.innerHTML = "✓ Copied!";
    setTimeout(() => {
      btn.innerHTML = originalText;
    }, 2000);
  };

  document.getElementById("close-modal-btn").onclick = () => {
    overlay.remove();
  };

  // Close on overlay click
  overlay.onclick = (e) => {
    if (e.target === overlay) {
      overlay.remove();
    }
  };
}

function showOptimizationError(error) {
  // Remove loading modal if exists
  const loadingModal = document.getElementById("prompt-compiler-loading-modal");
  if (loadingModal) loadingModal.remove();

  const overlay = document.createElement("div");
  overlay.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.7);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 99999;
  `;

  const modal = document.createElement("div");
  modal.style.cssText = `
    background: white;
    border-radius: 12px;
    padding: 24px;
    max-width: 450px;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  `;

  modal.innerHTML = `
    <div style="margin-bottom: 16px;">
      <h2 style="margin: 0 0 8px 0; color: #d32f2f; font-size: 18px;">❌ Optimization Failed</h2>
      <p style="margin: 0 0 12px 0; color: #666; font-size: 14px; line-height: 1.5;">
        ${escapeHtml(error)}
      </p>
      <div style="background: #fff3e0; border-left: 4px solid #ff9800; padding: 12px; border-radius: 4px; margin-bottom: 12px;">
        <p style="margin: 0; color: #f57c00; font-size: 12px; font-weight: bold;">💡 Troubleshooting:</p>
        <ul style="margin: 8px 0 0 0; padding-left: 16px; color: #666; font-size: 12px;">
          <li>Make sure backend is running: <code style="background: #f5f5f5; padding: 2px 4px; border-radius: 2px;">python -m uvicorn app.main:app --reload</code></li>
          <li>Check if API is accessible: <a href="http://localhost:8000" target="_blank" style="color: #667eea; text-decoration: none;">http://localhost:8000</a></li>
          <li>Try refreshing ChatGPT (Ctrl+Shift+R)</li>
        </ul>
      </div>
    </div>
    <button style="
      width: 100%;
      background: #667eea;
      color: white;
      border: none;
      padding: 10px;
      border-radius: 6px;
      cursor: pointer;
      font-weight: bold;
    ">Close</button>
  `;

  overlay.appendChild(modal);
  document.body.appendChild(overlay);

  overlay.onclick = (e) => {
    if (e.target === overlay) overlay.remove();
  };
  modal.querySelector("button").onclick = () => overlay.remove();
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

// Initialize when page loads
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", injectOptimizerUI);
} else {
  injectOptimizerUI();
}

// Re-inject after page updates
const observer = new MutationObserver(() => {
  // Check if button already exists
  if (document.getElementById("prompt-compiler-button-container")) {
    return;
  }

  // Use same smart selector as injectOptimizerUI
  let textarea = document.querySelector("textarea[rows][placeholder]");
  
  if (!textarea) {
    textarea = document.querySelector("[contenteditable='true'][aria-label*='message'], [contenteditable='true'][aria-label*='Message']");
  }
  
  if (!textarea) {
    const allTextareas = document.querySelectorAll("textarea");
    for (let ta of allTextareas) {
      const style = window.getComputedStyle(ta);
      if (style.display !== "none" && style.visibility !== "hidden") {
        const rect = ta.getBoundingClientRect();
        if (rect.height > 50) {
          textarea = ta;
          break;
        }
      }
    }
  }
  
  if (!textarea) {
    const editableDivs = document.querySelectorAll("[contenteditable='true']");
    for (let div of editableDivs) {
      const style = window.getComputedStyle(div);
      if (style.display !== "none" && style.visibility !== "hidden") {
        const rect = div.getBoundingClientRect();
        if (rect.height > 40 && rect.top > window.innerHeight - 300) {
          textarea = div;
          break;
        }
      }
    }
  }
  
  if (textarea) {
    if (textarea.tagName && textarea.tagName.toLowerCase() === "textarea") {
      attachOptimizerButton(textarea);
    } else {
      attachOptimizerButtonToDiv(textarea);
    }
  }
});

observer.observe(document.body, {
  childList: true,
  subtree: true
});

console.log("Prompt Compiler Extension ready - click ✨ Optimize button when typing in ChatGPT");
