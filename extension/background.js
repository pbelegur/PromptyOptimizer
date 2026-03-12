// Configuration
const API_BASE = "http://localhost:8000";

console.log("Background service worker initialized...");

// PRIMARY MESSAGE HANDLER - MUST BE AT TOP LEVEL
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log("Message received:", request.action);
  
  if (request.action === "optimizePrompt") {
    // Process async and store result in chrome.storage
    optimizePrompt(request.prompt)
      .then(result => {
        console.log("Optimization result:", result.success ? "success" : "error");
        // Send result immediately via sendResponse (popup is waiting)
        sendResponse(result);
      })
      .catch(error => {
        console.error("Optimization error:", error);
        sendResponse({ error: error.message, success: false });
      });
    
    // Return true to indicate we'll send response asynchronously
    return true;
  }
  
  // Handle other messages
  if (request.action === "ping") {
    sendResponse({ status: "ok" });
    return false;
  }
});

async function optimizePrompt(prompt) {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 70000);

    console.log("API request started at:", new Date().toISOString());

    const response = await fetch(`${API_BASE}/api/compiler/compile`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        text: prompt,
        task_type: "auto",
        show_analysis: true
      }),
      signal: controller.signal
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      throw new Error(`API Error: ${response.status} ${response.statusText}`);
    }

    const data = await response.json();
    
    console.log("API response received at:", new Date().toISOString());
    
    // Process variants to include all options
    const variants = (data.optimized.variants || []).map(variant => ({
      llm_name: variant.llm_name,
      prompt_text: variant.prompt_text,
      quality_improvement: Math.round(variant.quality_improvement || 0),
      token_savings: data.optimized.original_tokens - variant.token_count,
      token_count: variant.token_count
    }));
    
    return {
      success: true,
      original_prompt: data.original_prompt,
      optimized_prompt: data.optimized.recommended_variant.prompt_text,
      recommended_llm: data.optimized.recommended_variant.llm_name,
      quality_improvement: Math.round(data.quality_check.metrics.overall_quality),
      clarity_score: Math.round(data.analyzed.clarity_score),
      token_savings: data.optimized.original_tokens - data.optimized.recommended_variant.token_count,
      issues: data.quality_check.issues.map(i => i.issue),
      suggestions: data.quality_check.suggestions || (data.analyzed.recommendations || []),
      optimized: {
        variants: variants
      }
    };
  } catch (error) {
    console.error("Error optimizing prompt:", error);
    
    let errorMessage = error.message;
    if (error.name === "AbortError") {
      errorMessage = "Request timed out (70s). Backend may be overloaded or not running at http://localhost:8000";
    } else if (error.message.includes("Failed to fetch")) {
      errorMessage = "Cannot connect to API at http://localhost:8000. Make sure backend is running!";
    }
    
    return {
      success: false,
      error: errorMessage
    };
  }
}
