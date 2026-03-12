from fastapi import APIRouter, HTTPException
from typing import List
import time
import logging

from models.prompt_model import PromptRequest, PromptResponse, ParsedPrompt
from app.services.prompt_service import get_parser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/prompts", tags=["prompts"])


@router.post("/parse", response_model=PromptResponse)
async def parse_prompt(request: PromptRequest) -> PromptResponse:
    """
    Parse a single prompt and extract linguistic features.
    
    Args:
        request: PromptRequest with text and analysis options
        
    Returns:
        PromptResponse with ParsedPrompt data
    """
    start_time = time.time()
    
    try:
        if not request.text or len(request.text.strip()) == 0:
            return PromptResponse(
                success=False,
                error="Prompt text cannot be empty",
                processing_time_ms=0
            )
        
        parser = get_parser()
        parsed_prompt = parser.parse_prompt(
            request.text,
            analyze_semantics=request.analyze_semantics,
            extract_entities=request.extract_entities
        )
        
        processing_time_ms = (time.time() - start_time) * 1000
        
        return PromptResponse(
            success=True,
            data=parsed_prompt,
            processing_time_ms=processing_time_ms
        )
    
    except Exception as e:
        logger.error(f"Error parsing prompt: {e}")
        return PromptResponse(
            success=False,
            error=str(e),
            processing_time_ms=(time.time() - start_time) * 1000
        )


@router.post("/batch-parse")
async def batch_parse_prompts(requests: List[PromptRequest]) -> dict:
    """
    Parse multiple prompts in batch.
    
    Args:
        requests: List of PromptRequest objects
        
    Returns:
        Dictionary with parsed results
    """
    start_time = time.time()
    
    try:
        if not requests:
            return {
                "success": False,
                "error": "No prompts provided",
                "processing_time_ms": 0
            }
        
        parser = get_parser()
        texts = [req.text for req in requests]
        analyze_sem = requests[0].analyze_semantics if requests else False
        
        parsed_prompts = parser.batch_parse(texts, analyze_semantics=analyze_sem)
        
        processing_time_ms = (time.time() - start_time) * 1000
        
        return {
            "success": True,
            "count": len(parsed_prompts),
            "data": parsed_prompts,
            "processing_time_ms": processing_time_ms
        }
    
    except Exception as e:
        logger.error(f"Error batch parsing prompts: {e}")
        return {
            "success": False,
            "error": str(e),
            "processing_time_ms": (time.time() - start_time) * 1000
        }


@router.get("/stats")
async def get_prompt_statistics(text: str) -> dict:
    """
    Get detailed statistics about a prompt without full parsing.
    
    Args:
        text: The prompt text to analyze
        
    Returns:
        Dictionary with statistics
    """
    start_time = time.time()
    
    try:
        if not text or len(text.strip()) == 0:
            return {
                "success": False,
                "error": "Prompt text cannot be empty"
            }
        
        parser = get_parser()
        stats = parser.get_prompt_statistics(text)
        
        processing_time_ms = (time.time() - start_time) * 1000
        stats["processing_time_ms"] = processing_time_ms
        stats["success"] = True
        
        return stats
    
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return {
            "success": False,
            "error": str(e),
            "processing_time_ms": (time.time() - start_time) * 1000
        }


@router.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint to verify parser is loaded.
    """
    try:
        parser = get_parser()
        models_info = {
            "spacy": parser.nlp.meta.get('lang', 'not loaded') if parser.nlp else 'not loaded',
            "sentence_transformer": "all-MiniLM-L6-v2" if parser.sentence_model else 'not loaded',
            "tokenizer": parser.token_counter.model if parser.token_counter else 'not loaded'
        }
        return {
            "status": "healthy",
            "parser_initialized": parser is not None,
            "models_loaded": parser._models_loaded if parser else False,
            "models": models_info
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }
