import logging
from typing import List, Optional
from models.prompt_model import (
    QualityMetrics, PromptIssue, QualityCheckResult, QualityComparison,
    QualityCheckRequest
)
from app.utils.token_utils import TokenCounter

logger = logging.getLogger(__name__)


class QualityEstimatorService:
    """
    Quality estimator that scores prompts and identifies
    issues and improvements needed.
    """
    
    def __init__(self):
        self.token_counter = TokenCounter()
        self.common_issues = {
            "vague_adjectives": {
                "words": ["good", "nice", "bad", "cool", "awesome", "amazing", "better"],
                "suggestion": "Replace with specific descriptors",
                "impact": "Reduces clarity and consistency"
            },
            "missing_context": {
                "words": ["it", "that", "this", "thing", "stuff"],
                "suggestion": "Use explicit noun phrases instead of pronouns",
                "impact": "Creates ambiguity about what you're referring to"
            },
            "passive_voice": {
                "pattern": " is being " or " be ",
                "suggestion": "Use active voice for clearer intent",
                "impact": "Makes meaning less direct"
            },
            "excessive_modifiers": {
                "pattern": "multiple adjectives",
                "suggestion": "Use the most impactful descriptors",
                "impact": "Increases tokens without proportional improvement"
            },
        }
    
    def check_quality(self, request: QualityCheckRequest) -> QualityCheckResult:
        """Check quality of a prompt and optionally compare with another."""
        text = request.text
        
        # Calculate metrics
        metrics = self._calculate_metrics(text)
        
        # Identify issues
        issues = self._identify_issues(text)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(text, metrics, issues)
        
        # Optional comparison
        comparison = None
        if request.compare_with:
            comparison = self._compare_prompts(text, request.compare_with)
        
        return QualityCheckResult(
            prompt=text,
            metrics=metrics,
            issues=issues,
            suggestions=suggestions,
            comparison=comparison
        )
    
    def _calculate_metrics(self, text: str) -> QualityMetrics:
        """Calculate quality metrics for a prompt."""
        # Ambiguity score (lower is better = clearer)
        ambiguity_score = self._calculate_ambiguity(text)
        
        # Completeness score (higher is better = more detailed)
        completeness_score = self._calculate_completeness(text)
        
        # Efficiency score (higher is better = fewer tokens)
        efficiency_score = self._calculate_efficiency(text)
        
        # Clarity score (derived from ambiguity)
        clarity_score = 100 - ambiguity_score
        
        # Overall quality (weighted average)
        overall_quality = (clarity_score * 0.4 + completeness_score * 0.35 + efficiency_score * 0.25)
        
        return QualityMetrics(
            ambiguity_score=ambiguity_score,
            completeness_score=completeness_score,
            efficiency_score=efficiency_score,
            clarity_score=clarity_score,
            overall_quality=overall_quality
        )
    
    def _calculate_ambiguity(self, text: str) -> float:
        """
        Calculate ambiguity score (0-100, lower is clearer).
        Check for vague words, pronouns, missing context.
        """
        score = 0
        text_lower = text.lower()
        words = text_lower.split()
        
        # Check for vague descriptors
        vague_count = 0
        vague_words = ["good", "nice", "bad", "cool", "awesome", "amazing", "better", "thing", "stuff"]
        for word in words:
            if word.strip(".,!?") in vague_words:
                vague_count += 1
                score += 5
        
        # Check for pronouns without clear antecedents
        pronouns = ["it", "that", "this", "they", "them"]
        for pronoun in pronouns:
            score += text_lower.count(f" {pronoun} ") * 3
        
        # Check for missing key information
        if len(words) < 5:
            score += 20  # Too short, likely incomplete
        
        # Check for specific vs general language
        specific_words = ["specifically", "exactly", "precisely", "particular"]
        general_words = ["general", "something", "anything", "everything"]
        
        specificity_ratio = sum(1 for w in words if w in specific_words) / max(1, sum(1 for w in words if w in general_words))
        if specificity_ratio < 0.5:
            score += 10
        
        # Check for question marks (can indicate uncertainty)
        if "?" in text:
            score += 5
        
        return min(100, score)
    
    def _calculate_completeness(self, text: str) -> float:
        """
        Calculate completeness score (0-100, higher is more complete).
        Check for descriptive details, specificity, parameters.
        """
        score = 50  # Start at mid-range
        words = text.lower().split()
        
        # Reward word count (more detail = more complete)
        word_count = len(words)
        if word_count < 5:
            score = 20
        elif word_count < 10:
            score = 40
        elif word_count < 20:
            score = 65
        elif word_count < 40:
            score = 80
        else:
            score = 95
        
        # Check for descriptive elements
        descriptive_words = ["detailed", "specific", "particular", "define", "describe", "explain"]
        for word in descriptive_words:
            if word in text.lower():
                score = min(100, score + 10)
        
        # Check for constraints or requirements
        constraint_words = ["should", "must", "require", "only", "exclude", "not"]
        constraint_count = sum(1 for word in constraint_words if word in text.lower())
        if constraint_count > 0:
            score = min(100, score + 5)
        
        # Check for examples or references
        if '"' in text or "'" in text or "for example" in text.lower():
            score = min(100, score + 8)
        
        return min(100, score)
    
    def _calculate_efficiency(self, text: str) -> float:
        """
        Calculate efficiency score (0-100, higher is better).
        Fewer tokens while maintaining clarity = more efficient
        """
        token_count = self.token_counter.count_tokens(text)
        word_count = len(text.split())
        
        # Ideal token-to-word ratio is around 1.3:1
        ideal_tokens = word_count * 1.3
        actual_tokens = token_count
        
        # Score based on ratio
        if actual_tokens <= ideal_tokens * 0.9:
            score = 95  # Very efficient
        elif actual_tokens <= ideal_tokens:
            score = 85  # Efficient
        elif actual_tokens <= ideal_tokens * 1.2:
            score = 70  # Moderate
        elif actual_tokens <= ideal_tokens * 1.5:
            score = 50  # Somewhat inefficient
        else:
            score = 30  # Inefficient
        
        return score
    
    def _identify_issues(self, text: str) -> List[PromptIssue]:
        """Identify specific issues in the prompt."""
        issues = []
        text_lower = text.lower()
        words = text.split()
        
        # Check for vague adjectives
        vague_adjectives = ["good", "nice", "bad", "cool", "awesome", "amazing", "better"]
        for adj in vague_adjectives:
            if adj in text_lower:
                issues.append(PromptIssue(
                    severity="medium",
                    issue=f"Vague adjective: '{adj}'",
                    suggestion=f"Replace with specific descriptors (e.g., use 'detailed', 'vibrant', 'elegant' instead)",
                    impact="Reduces output consistency and quality"
                ))
                break
        
        # Check for pronouns
        pronouns = [" it ", " that ", " this ", " they ", " them "]
        for pronoun in pronouns:
            if pronoun in f" {text_lower} ":
                issues.append(PromptIssue(
                    severity="medium",
                    issue=f"Unclear pronoun usage",
                    suggestion="Use explicit nouns instead of pronouns for clarity",
                    impact="Creates ambiguity about what you're referring to"
                ))
                break
        
        # Check for insufficient detail
        if len(words) < 5:
            issues.append(PromptIssue(
                severity="high",
                issue="Prompt is too short and lacks detail",
                suggestion="Add more specific details about what you want",
                impact="AI models may produce generic or incorrect results"
            ))
        
        # Check for missing context
        if "where" not in text_lower and "when" not in text_lower and "how" not in text_lower:
            if any(word in text_lower for word in ["image", "picture", "photo", "create", "generate"]):
                issues.append(PromptIssue(
                    severity="low",
                    issue="Could benefit from more contextual information",
                    suggestion="Add details about setting, style, or context",
                    impact="Results may lack the specific character you envisioned"
                ))
        
        # Check for contradictions
        opposite_pairs = [
            ("realistic", "cartoon"),
            ("serious", "funny"),
            ("bright", "dark"),
            ("detailed", "simple"),
        ]
        for word1, word2 in opposite_pairs:
            if word1 in text_lower and word2 in text_lower:
                issues.append(PromptIssue(
                    severity="high",
                    issue=f"Contradictory descriptors: '{word1}' and '{word2}'",
                    suggestion=f"Choose one artistic direction (prefer '{word1}' or '{word2}')",
                    impact="Creates conflicting visual instructions"
                ))
                break
        
        return issues
    
    def _generate_suggestions(self, text: str, metrics: QualityMetrics, 
                            issues: List[PromptIssue]) -> List[str]:
        """Generate actionable suggestions for improvement."""
        suggestions = []
        
        # Based on ambiguity score
        if metrics.ambiguity_score > 60:
            suggestions.append("🔴 Use more specific, concrete language to reduce ambiguity")
        elif metrics.ambiguity_score > 40:
            suggestions.append("🟡 Consider being more specific in key areas")
        
        # Based on completeness
        if metrics.completeness_score < 40:
            suggestions.append("Add more descriptive details about the subject and desired outcome")
        
        # Based on efficiency
        if metrics.efficiency_score < 60:
            suggestions.append("Try removing redundant words while keeping the essential information")
        
        # Based on identified issues
        if issues:
            for issue in issues:
                if issue.severity == "high":
                    suggestions.append(f"⚠️ {issue.suggestion}")
                else:
                    suggestions.append(f"💡 {issue.suggestion}")
        
        # Positive reinforcement
        if metrics.overall_quality > 75:
            suggestions.append("✓ This is a well-formed prompt! Consider these minor refinements:")
        
        return suggestions
    
    def _compare_prompts(self, original: str, optimized: str) -> QualityComparison:
        """Compare original and optimized prompts."""
        original_metrics = self._calculate_metrics(original)
        optimized_metrics = self._calculate_metrics(optimized)
        
        # Calculate improvements
        improvements = {
            "clarity": optimized_metrics.clarity_score - original_metrics.clarity_score,
            "completeness": optimized_metrics.completeness_score - original_metrics.completeness_score,
            "efficiency": optimized_metrics.efficiency_score - original_metrics.efficiency_score,
            "overall_quality": optimized_metrics.overall_quality - original_metrics.overall_quality,
        }
        
        # Estimate improvement
        if improvements["overall_quality"] > 30:
            estimated = f"{improvements['overall_quality']:.0f}% improvement in overall quality"
        elif improvements["overall_quality"] > 15:
            estimated = f"{improvements['overall_quality']:.0f}% improvement in quality"
        else:
            estimated = "Minor improvements"
        
        # Get issues from both
        original_issues = self._identify_issues(original)
        optimized_issues = self._identify_issues(optimized)
        
        # What was resolved
        resolved = [i.issue for i in original_issues if i not in optimized_issues]
        remaining = optimized_issues
        
        return QualityComparison(
            original_prompt=original,
            optimized_prompt=optimized,
            original_metrics=original_metrics,
            optimized_metrics=optimized_metrics,
            improvements=improvements,
            estimated_improvement=estimated,
            issues_resolved=resolved,
            remaining_issues=remaining
        )
