from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime


class Token(BaseModel):
    """Token representation"""
    text: str
    token_id: int
    position: int
    is_entity: bool = False


class Entity(BaseModel):
    """Named Entity Recognition result"""
    text: str
    label: str
    start: int
    end: int
    confidence: float = 0.0


class ParsedPrompt(BaseModel):
    """Parsed prompt with all extracted information"""
    original_text: str
    tokens: List[Token]
    entities: List[Entity]
    intent: str
    keywords: List[str]
    token_count: int
    semantic_vector: Optional[List[float]] = None
    metadata: Dict = {}
    created_at: datetime = None
    
    def __init__(self, **data):
        super().__init__(**data)
        if self.created_at is None:
            self.created_at = datetime.now()


class PromptRequest(BaseModel):
    """Request model for prompt parsing"""
    text: str
    analyze_semantics: bool = False
    extract_entities: bool = True


class PromptResponse(BaseModel):
    """Response model for parsed prompt"""
    success: bool
    data: Optional[ParsedPrompt] = None
    error: Optional[str] = None
    processing_time_ms: float


# ============ CLARIFIER ENGINE MODELS ============

class ClarificationOption(BaseModel):
    """Single clarification option"""
    category: str  # "format", "style", "quality", "setting", etc.
    value: str
    description: str
    icon: str = "▪"


class ClarificationQuestion(BaseModel):
    """Question to clarify ambiguous prompt"""
    question: str
    category: str
    options: List[str]


class ClarificationResult(BaseModel):
    """Result from clarifier engine"""
    original_prompt: str
    detected_gaps: List[str]
    missing_information: List[str]
    questions: List[ClarificationQuestion]
    suggested_categories: Dict[str, List[ClarificationOption]]
    clarity_score: float  # 0-100
    recommendations: List[str]


class UserSelections(BaseModel):
    """User selections for filling gaps"""
    category: str
    selected_values: List[str]


class ClarifierRequest(BaseModel):
    """Request to clarify a prompt"""
    text: str
    user_selections: Optional[List[UserSelections]] = None


# ============ OPTIMIZER ENGINE MODELS ============

class OptimizedPromptVariant(BaseModel):
    """Single optimized prompt for a specific LLM"""
    llm_name: str
    prompt_text: str
    token_count: int
    token_savings: float  # percentage
    quality_improvement: float  # 0-100
    formatting_tips: List[str]
    expected_quality: str  # "good", "excellent", "masterpiece"


class OptimizerResult(BaseModel):
    """Result from optimizer engine"""
    original_prompt: str
    original_tokens: int
    variants: List[OptimizedPromptVariant]
    recommended_variant: OptimizedPromptVariant
    optimization_notes: List[str]
    best_for: Dict[str, str]  # use case -> recommendation


class OptimizerRequest(BaseModel):
    """Request to optimize a prompt"""
    text: str
    target_llms: Optional[List[str]] = None  # ["dalle", "midjourney", "gpt4"]
    focus: str = "balanced"  # "conciseness", "quality", "balanced"


# ============ QUALITY ESTIMATOR MODELS ============

class PromptIssue(BaseModel):
    """Single issue found in prompt"""
    severity: str  # "low", "medium", "high"
    issue: str
    suggestion: str
    impact: str  # what it affects


class QualityMetrics(BaseModel):
    """Quality metrics for a prompt"""
    ambiguity_score: float  # 0-100 (lower = clearer)
    completeness_score: float  # 0-100 (higher = more details)
    efficiency_score: float  # 0-100 (lower tokens = higher)
    clarity_score: float  # 0-100 (derived score)
    overall_quality: float  # 0-100


class QualityComparison(BaseModel):
    """Comparison between two prompts"""
    original_prompt: str
    optimized_prompt: str
    original_metrics: QualityMetrics
    optimized_metrics: QualityMetrics
    improvements: Dict[str, float]
    estimated_improvement: str  # "50% better", "2x clearer", etc.
    issues_resolved: List[str]
    remaining_issues: List[PromptIssue]


class QualityCheckRequest(BaseModel):
    """Request quality check for a prompt"""
    text: str
    compare_with: Optional[str] = None


class QualityCheckResult(BaseModel):
    """Result from quality estimator"""
    prompt: str
    metrics: QualityMetrics
    issues: List[PromptIssue]
    suggestions: List[str]
    comparison: Optional[QualityComparison] = None


# ============ END-TO-END COMPILER MODELS ============

class CompilerRequest(BaseModel):
    """Full request to compile a prompt end-to-end"""
    text: str
    task_type: str = "auto"  # "image", "code", "writing", "analysis", "auto"
    user_selections: Optional[List[UserSelections]] = None
    target_llms: Optional[List[str]] = None
    show_analysis: bool = True


class CompilerResult(BaseModel):
    """Complete compiled prompt result"""
    original_prompt: str
    analyzed: ParsedPrompt
    clarified: ClarificationResult
    optimized: OptimizerResult
    quality_check: QualityCheckResult
    recommended_prompt: str
    recommended_llm: str
    processing_summary: Dict
    total_processing_time_ms: float
