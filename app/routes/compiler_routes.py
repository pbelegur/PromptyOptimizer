from fastapi import APIRouter, HTTPException
import time
import logging

from models.prompt_model import (
    ClarifierRequest, ClarificationResult,
    OptimizerRequest, OptimizerResult,
    QualityCheckRequest, QualityCheckResult,
    CompilerRequest, CompilerResult
)
from app.services.prompt_service import get_parser
from app.services.clarifier_service import PromptClarifierService
from app.services.optimizer_service import PromptOptimizerService
from app.services.quality_estimator_service import QualityEstimatorService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/compiler", tags=["compiler"])

# Initialize services
_clarifier = None
_optimizer = None
_quality_estimator = None


def get_clarifier() -> PromptClarifierService:
    global _clarifier
    if _clarifier is None:
        _clarifier = PromptClarifierService()
    return _clarifier


def get_optimizer() -> PromptOptimizerService:
    global _optimizer
    if _optimizer is None:
        _optimizer = PromptOptimizerService()
    return _optimizer


def get_quality_estimator() -> QualityEstimatorService:
    global _quality_estimator
    if _quality_estimator is None:
        _quality_estimator = QualityEstimatorService()
    return _quality_estimator


# ============ CLARIFIER ENDPOINTS ============

@router.post("/clarify", response_model=ClarificationResult)
async def clarify_prompt(request: ClarifierRequest) -> ClarificationResult:
    """
    Analyze a vague prompt and identify gaps that need clarification.
    Suggests options to fill the gaps.
    
    Example:
        input: "give me a picture of a old man smoking"
        output: detected gaps, suggested categories, clarification questions
    """
    start_time = time.time()
    
    try:
        if not request.text or len(request.text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Prompt text cannot be empty")
        
        clarifier = get_clarifier()
        result = clarifier.clarify_prompt(request)
        
        logger.info(f"Clarified prompt in {time.time() - start_time:.2f}s")
        return result
    
    except Exception as e:
        logger.error(f"Error clarifying prompt: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ OPTIMIZER ENDPOINTS ============

@router.post("/optimize", response_model=OptimizerResult)
async def optimize_prompt(request: OptimizerRequest) -> OptimizerResult:
    """
    Optimize a prompt for multiple LLM targets.
    Returns multiple variants, each optimized for specific LLMs.
    
    Example:
        input: "Write Python code that calculates factorial"
        output: variants optimized for GPT-4, Claude, etc.
    """
    start_time = time.time()
    
    try:
        if not request.text or len(request.text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Prompt text cannot be empty")
        
        optimizer = get_optimizer()
        result = optimizer.optimize_prompt(request)
        
        logger.info(f"Optimized prompt in {time.time() - start_time:.2f}s")
        return result
    
    except Exception as e:
        logger.error(f"Error optimizing prompt: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ QUALITY ESTIMATOR ENDPOINTS ============

@router.post("/check-quality", response_model=QualityCheckResult)
async def check_quality(request: QualityCheckRequest) -> QualityCheckResult:
    """
    Check the quality of a prompt and identify issues.
    Optionally compare with an optimized version.
    
    Returns:
        - Clarity score
        - Completeness score
        - Efficiency score
        - Specific issues found
        - Actionable suggestions
        - Optional comparison metrics
    """
    start_time = time.time()
    
    try:
        if not request.text or len(request.text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Prompt text cannot be empty")
        
        quality_estimator = get_quality_estimator()
        result = quality_estimator.check_quality(request)
        
        logger.info(f"Quality check completed in {time.time() - start_time:.2f}s")
        return result
    
    except Exception as e:
        logger.error(f"Error checking quality: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ END-TO-END COMPILER ENDPOINT ============

@router.post("/compile", response_model=CompilerResult)
async def compile_prompt(request: CompilerRequest) -> CompilerResult:
    """
    Full end-to-end prompt compilation process:
    1. Parse the vague input
    2. Clarify gaps and suggest options
    3. Optimize for target LLMs
    4. Check quality and provide comparison
    
    This is the main endpoint that brings everything together.
    
    Example Input:
        {
            "text": "give me a picture of a old man smoking",
            "task_type": "auto",
            "show_analysis": true
        }
    """
    start_time = time.time()
    times = {}
    
    try:
        if not request.text or len(request.text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Prompt text cannot be empty")
        
        # Step 1: Parse the prompt
        t1 = time.time()
        parser = get_parser()
        analyzed = parser.parse_prompt(request.text, analyze_semantics=False)
        times["parsing"] = time.time() - t1
        
        # Step 2: Clarify the prompt
        t2 = time.time()
        clarifier = get_clarifier()
        clarify_request = ClarifierRequest(
            text=request.text,
            user_selections=request.user_selections
        )
        clarified = clarifier.clarify_prompt(clarify_request)
        times["clarification"] = time.time() - t2
        
        # Step 3: Optimize the prompt
        t3 = time.time()
        optimizer = get_optimizer()
        optimize_request = OptimizerRequest(
            text=request.text,
            target_llms=request.target_llms,
            focus="balanced"
        )
        optimized = optimizer.optimize_prompt(optimize_request)
        times["optimization"] = time.time() - t3
        
        # Step 4: Check quality (compare original vs optimized)
        t4 = time.time()
        quality_estimator = get_quality_estimator()
        quality_request = QualityCheckRequest(
            text=request.text,
            compare_with=optimized.recommended_variant.prompt_text if optimized.recommended_variant else None
        )
        quality_check = quality_estimator.check_quality(quality_request)
        times["quality_check"] = time.time() - t4
        
        # Determine recommended prompt and LLM
        recommended_prompt = optimized.recommended_variant.prompt_text if optimized.recommended_variant else request.text
        recommended_llm = optimized.recommended_variant.llm_name if optimized.recommended_variant else "General"
        
        total_time = time.time() - start_time
        
        return CompilerResult(
            original_prompt=request.text,
            analyzed=analyzed,
            clarified=clarified,
            optimized=optimized,
            quality_check=quality_check,
            recommended_prompt=recommended_prompt,
            recommended_llm=recommended_llm,
            processing_summary={
                "parsing_ms": f"{times['parsing']*1000:.1f}",
                "clarification_ms": f"{times['clarification']*1000:.1f}",
                "optimization_ms": f"{times['optimization']*1000:.1f}",
                "quality_check_ms": f"{times['quality_check']*1000:.1f}",
            },
            total_processing_time_ms=total_time * 1000
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in prompt compilation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ HELPER ENDPOINTS ============

@router.get("/services-status")
async def services_status() -> dict:
    """Check the status of all compiler services."""
    try:
        clarifier = get_clarifier()
        optimizer = get_optimizer()
        quality_estimator = get_quality_estimator()
        
        return {
            "status": "healthy",
            "services": {
                "clarifier": "ready" if clarifier else "error",
                "optimizer": "ready" if optimizer else "error",
                "quality_estimator": "ready" if quality_estimator else "error",
            },
            "llm_targets": list(optimizer.llm_formats.keys()) if optimizer else [],
            "message": "All compiler services are operational"
        }
    except Exception as e:
        logger.error(f"Error checking service status: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@router.post("/batch-compile")
async def batch_compile_prompts(requests: list[CompilerRequest]) -> dict:
    """
    Compile multiple prompts in batch.
    """
    start_time = time.time()
    
    try:
        if not requests:
            raise HTTPException(status_code=400, detail="No prompts provided")
        
        results = []
        for req in requests:
            try:
                # Reuse the single compile logic for each prompt
                result = await compile_prompt(req)
                results.append({
                    "success": True,
                    "original": req.text,
                    "recommended_prompt": result.recommended_prompt,
                    "recommended_llm": result.recommended_llm,
                    "quality_score": result.quality_check.metrics.overall_quality
                })
            except Exception as e:
                results.append({
                    "success": False,
                    "original": req.text,
                    "error": str(e)
                })
        
        total_time = time.time() - start_time
        
        return {
            "success": True,
            "total_prompts": len(requests),
            "successful": sum(1 for r in results if r.get("success")),
            "failed": sum(1 for r in results if not r.get("success")),
            "results": results,
            "processing_time_ms": total_time * 1000
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch compilation: {e}")
        raise HTTPException(status_code=500, detail=str(e))
