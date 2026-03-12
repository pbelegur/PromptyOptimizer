import logging
from typing import List, Dict, Optional
from models.prompt_model import (
    OptimizedPromptVariant, OptimizerResult, OptimizerRequest
)
from app.utils.token_utils import TokenCounter

logger = logging.getLogger(__name__)


class PromptOptimizerService:
    """
    Optimizer engine that transforms vague prompts into
    optimized versions for specific LLMs.
    """
    
    def __init__(self):
        self.token_counter = TokenCounter()
        self.llm_formats = {
            "dalle": {
                "name": "DALL-E 3",
                "best_for": "Image generation",
                "style": "natural language, descriptive",
                "constraints": ["No negative prompts", "Avoid brand names"],
                "tips": ["Use adjectives", "Describe composition", "Specify lighting"]
            },
            "midjourney": {
                "name": "Midjourney v6",
                "best_for": "Artistic image generation",
                "style": "stylized, technical parameters",
                "constraints": ["Use -- parameters", "Aspect ratio notation"],
                "tips": ["Add art references", "Use --ar for aspect ratio", "Add --niji for anime"]
            },
            "gpt4": {
                "name": "GPT-4",
                "best_for": "Text analysis and generation",
                "style": "structured, detailed instructions",
                "constraints": ["Use context and examples", "Define expected output format"],
                "tips": ["Include examples", "Specify format", "Add constraints"]
            },
            "claude": {
                "name": "Claude 3 (Sonnet/Opus)",
                "best_for": "Reasoning and analysis",
                "style": "conversational, context-rich",
                "constraints": ["Be explicit with instructions"],
                "tips": ["Provide context", "Ask for reasoning", "Use XML for structure"]
            },
            "gpt-vision": {
                "name": "GPT-4 Vision",
                "best_for": "Image analysis",
                "style": "analytical, specific questions",
                "constraints": ["Focus on what to analyze"],
                "tips": ["Ask specific questions", "Define analysis criteria"]
            },
        }
    
    def optimize_prompt(self, request: OptimizerRequest) -> OptimizerResult:
        """
        Optimize a prompt for multiple LLM targets.
        """
        original_text = request.text
        original_tokens = self.token_counter.count_tokens(original_text)
        
        # Determine target LLMs
        target_llms = request.target_llms or list(self.llm_formats.keys())[:3]
        
        # Generate variants for each LLM
        variants = []
        for llm_name in target_llms:
            if llm_name not in self.llm_formats:
                logger.warning(f"Unknown LLM: {llm_name}")
                continue
            
            variant = self._optimize_for_llm(
                original_text,
                original_tokens,
                llm_name,
                request.focus
            )
            variants.append(variant)
        
        # Sort by quality improvement
        variants.sort(key=lambda v: v.quality_improvement, reverse=True)
        
        # Recommend the best variant
        recommended = variants[0] if variants else None
        
        # Generate notes
        notes = self._generate_optimization_notes(original_text, variants)
        
        # Determine best use cases
        best_for = self._get_best_for_mapping(variants)
        
        return OptimizerResult(
            original_prompt=original_text,
            original_tokens=original_tokens,
            variants=variants,
            recommended_variant=recommended,
            optimization_notes=notes,
            best_for=best_for
        )
    
    def _optimize_for_llm(self, text: str, original_tokens: int, 
                         llm_name: str, focus: str) -> OptimizedPromptVariant:
        """Optimize prompt for a specific LLM."""
        llm_info = self.llm_formats.get(llm_name, {})
        
        # Apply optimization strategies
        if "dalle" in llm_name.lower():
            optimized = self._optimize_dalle(text, focus)
        elif "midjourney" in llm_name.lower():
            optimized = self._optimize_midjourney(text, focus)
        elif "vision" in llm_name.lower():
            optimized = self._optimize_vision(text, focus)
        elif "gpt" in llm_name.lower() or "claude" in llm_name.lower():
            optimized = self._optimize_llm_text(text, focus)
        else:
            optimized = text
        
        # Calculate metrics
        optimized_tokens = self.token_counter.count_tokens(optimized)
        token_savings = ((original_tokens - optimized_tokens) / original_tokens * 100) if original_tokens > 0 else 0
        quality_improvement = self._calculate_quality_improvement(text, optimized, llm_name)
        expected_quality = self._estimate_quality(quality_improvement)
        
        return OptimizedPromptVariant(
            llm_name=llm_info.get("name", llm_name),
            prompt_text=optimized,
            token_count=optimized_tokens,
            token_savings=token_savings,
            quality_improvement=quality_improvement,
            formatting_tips=llm_info.get("tips", []),
            expected_quality=expected_quality
        )
    
    def _optimize_dalle(self, text: str, focus: str) -> str:
        """Optimize for DALL-E format."""
        # DALL-E prefers natural, descriptive language
        prompt = text.lower()
        
        # Remove words that don't add value
        prompt = prompt.replace(" please ", " ")
        prompt = prompt.replace(" give me ", " ")
        prompt = prompt.replace(" make ", " create ")
        prompt = prompt.replace("i want", "")
        
        # Enhance visual descriptions
        if "man" in prompt or "woman" in prompt or "person" in prompt:
            if "age" not in prompt.lower() and "year" not in prompt.lower():
                if "old" in prompt or "young" in prompt:
                    pass  # Keep as is
        
        # Add quality enhancers if not present
        if "quality" not in prompt.lower() and "high" not in prompt.lower():
            prompt += ", high quality, detailed, professional"
        
        # Capitalize first letter
        prompt = prompt.strip()
        prompt = prompt[0].upper() + prompt[1:] if len(prompt) > 0 else prompt
        
        return prompt
    
    def _optimize_midjourney(self, text: str, focus: str) -> str:
        """Optimize for Midjourney format."""
        prompt = text.lower()
        
        # Midjourney uses parameters
        prompt = prompt.replace(" give me ", " ")
        prompt = prompt.replace(" i want ", " ")
        prompt = prompt.replace(" make ", " ")
        
        # Add Midjourney quality parameters
        quality_params = []
        if "--" not in prompt:
            if "4k" in prompt or "8k" in prompt or "high quality" in prompt:
                quality_params.append("--q 2")  # Quality parameter
            if "realistic" in prompt:
                quality_params.append("--niji 0")  # Photorealistic
            elif "anime" in prompt or "illustration" in prompt:
                quality_params.append("--niji 5")  # Anime style
            
            # Add aspect ratio if not specified
            if "--ar" not in prompt:
                quality_params.append("--ar 16:9")  # Default widescreen
        
        prompt = prompt.strip()
        if quality_params:
            prompt = f"{prompt} {' '.join(quality_params)}"
        
        return prompt
    
    def _optimize_vision(self, text: str, focus: str) -> str:
        """Optimize for vision model analysis."""
        prompt = text.lower()
        
        # Vision models work better with specific questions
        if "?" not in prompt:
            prompt = f"Analyze this image: {prompt}. Provide a detailed description."
        
        # Add specific analysis requests
        if "describe" not in prompt and "analyze" not in prompt:
            prompt += " What are the key elements, subjects, and composition?"
        
        # Capitalize
        prompt = prompt.strip()
        prompt = prompt[0].upper() + prompt[1:] if len(prompt) > 0 else prompt
        
        return prompt
    
    def _optimize_llm_text(self, text: str, focus: str) -> str:
        """Optimize for text-based LLMs (GPT, Claude)."""
        prompt = text.strip()
        
        # Add structure for better responses
        if ":" not in prompt and "-" not in prompt:
            # Check if it looks like a question
            if prompt.endswith("?"):
                prompt += "\n\nPlease provide a detailed response with examples."
            # Check if it's a request to generate/write
            elif any(verb in prompt.lower() for verb in ["write", "create", "generate", "make"]):
                prompt += "\n\nRequirements:\n- Be specific\n- Include examples\n- Use clear formatting"
            # Check if it's a request to analyze
            elif any(verb in prompt.lower() for verb in ["analyze", "explain", "describe"]):
                prompt += "\n\nPlease explain step by step."
        
        return prompt
    
    def _calculate_quality_improvement(self, original: str, optimized: str, llm_name: str) -> float:
        """Calculate estimated quality improvement percentage."""
        score = 0.0
        
        # Check for added specificity
        original_words = set(original.lower().split())
        optimized_words = set(optimized.lower().split())
        
        # More specific words = better quality
        if len(optimized_words) > len(original_words):
            score += 20
        
        # Check for added structure (colons, dashes, newlines)
        structure_chars = ":-\n"
        original_structure = sum(original.count(c) for c in structure_chars)
        optimized_structure = sum(optimized.count(c) for c in structure_chars)
        
        if optimized_structure > original_structure:
            score += 15
        
        # Check for format-specific optimizations
        if "dalle" in llm_name.lower():
            if "high quality" in optimized.lower() or "detailed" in optimized.lower():
                score += 20
        elif "midjourney" in llm_name.lower():
            if "--" in optimized:
                score += 25
        elif "vision" in llm_name.lower():
            if "?" in optimized:
                score += 20
        else:
            if any(c in optimized for c in ":-\n"):
                score += 15
        
        return min(100, score)
    
    def _estimate_quality(self, improvement: float) -> str:
        """Estimate quality level based on improvement score."""
        if improvement >= 80:
            return "masterpiece"
        elif improvement >= 60:
            return "excellent"
        elif improvement >= 40:
            return "very good"
        elif improvement >= 20:
            return "good"
        else:
            return "adequate"
    
    def _generate_optimization_notes(self, original: str, variants: List[OptimizedPromptVariant]) -> List[str]:
        """Generate notes about the optimization."""
        notes = []
        
        if not variants:
            notes.append("No optimizations could be applied")
            return notes
        
        # Find best variant
        best_variant = max(variants, key=lambda v: v.quality_improvement)
        
        if best_variant.quality_improvement > 50:
            notes.append(f"✓ Significant improvement possible: {best_variant.quality_improvement:.0f}% quality boost")
        
        if any(v.token_count < len(original.split()) for v in variants):
            notes.append("✓ Optimized versions are more concise")
        
        if len(variants) > 1:
            avg_improvement = sum(v.quality_improvement for v in variants) / len(variants)
            notes.append(f"✓ Average quality improvement across formats: {avg_improvement:.0f}%")
        
        # Check for specific improvements
        for variant in variants:
            if "detailed" in variant.prompt_text.lower() and "detailed" not in original.lower():
                notes.append(f"✓ {variant.llm_name}: Added detail specification")
                break
        
        return notes
    
    def _get_best_for_mapping(self, variants: List[OptimizedPromptVariant]) -> Dict[str, str]:
        """Map best variants to use cases."""
        mapping = {}
        
        for variant in variants:
            if "dalle" in variant.llm_name.lower():
                mapping["image_generation"] = variant.llm_name
            elif "midjourney" in variant.llm_name.lower():
                mapping["artistic_images"] = variant.llm_name
            elif "vision" in variant.llm_name.lower():
                mapping["image_analysis"] = variant.llm_name
            elif "gpt" in variant.llm_name.lower():
                mapping["text_generation"] = variant.llm_name
            elif "claude" in variant.llm_name.lower():
                mapping["reasoning"] = variant.llm_name
        
        return mapping
