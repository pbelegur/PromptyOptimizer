import logging
from typing import List, Dict, Set
from models.prompt_model import (
    ClarificationResult, ClarificationQuestion, ClarificationOption,
    UserSelections, ClarifierRequest
)

logger = logging.getLogger(__name__)


class PromptClarifierService:
    """
    Clarifier engine that identifies gaps in vague prompts
    and suggests options to fill them.
    """
    
    # Knowledge base of common categories
    CLARIFICATION_CATEGORIES = {
        "image_generation": {
            "format": [
                ClarificationOption(category="format", value="photorealistic", 
                                   description="Photo-quality, realistic"),
                ClarificationOption(category="format", value="illustration",
                                   description="Digital or traditional art"),
                ClarificationOption(category="format", value="painting",
                                   description="Oil, watercolor, acrylic style"),
                ClarificationOption(category="format", value="sketch",
                                   description="Hand-drawn sketch"),
                ClarificationOption(category="format", value="3d_render",
                                   description="3D computer graphics"),
                ClarificationOption(category="format", value="animation",
                                   description="Animated or motion"),
            ],
            "style": [
                ClarificationOption(category="style", value="vintage",
                                   description="Retro 1950s-1980s aesthetic"),
                ClarificationOption(category="style", value="modern",
                                   description="Contemporary style"),
                ClarificationOption(category="style", value="cyberpunk",
                                   description="Futuristic, neon-lit"),
                ClarificationOption(category="style", value="fantasy",
                                   description="Magical, mystical elements"),
                ClarificationOption(category="style", value="surreal",
                                   description="Dreamlike, unusual"),
                ClarificationOption(category="style", value="minimalist",
                                   description="Simple, clean design"),
            ],
            "mood": [
                ClarificationOption(category="mood", value="dramatic",
                                   description="High contrast, emotional"),
                ClarificationOption(category="mood", value="calm",
                                   description="Peaceful, serene"),
                ClarificationOption(category="mood", value="vibrant",
                                   description="Bright, energetic colors"),
                ClarificationOption(category="mood", value="dark",
                                   description="Moody, low-key lighting"),
                ClarificationOption(category="mood", value="ethereal",
                                   description="Magical, otherworldly"),
            ],
            "quality": [
                ClarificationOption(category="quality", value="4k",
                                   description="4K ultra HD"),
                ClarificationOption(category="quality", value="8k",
                                   description="8K ultra detailed"),
                ClarificationOption(category="quality", value="hd",
                                   description="Standard HD quality"),
                ClarificationOption(category="quality", value="sketch",
                                   description="Quick sketch quality"),
            ],
        },
        "code_generation": {
            "language": [
                ClarificationOption(category="language", value="python",
                                   description="Python 3.x"),
                ClarificationOption(category="language", value="javascript",
                                   description="JavaScript/TypeScript"),
                ClarificationOption(category="language", value="java",
                                   description="Java"),
                ClarificationOption(category="language", value="csharp",
                                   description="C#"),
                ClarificationOption(category="language", value="sql",
                                   description="SQL/Database"),
            ],
            "style": [
                ClarificationOption(category="style", value="functional",
                                   description="Functional programming"),
                ClarificationOption(category="style", value="oop",
                                   description="Object-oriented"),
                ClarificationOption(category="style", value="procedural",
                                   description="Step-by-step logic"),
            ],
            "quality": [
                ClarificationOption(category="quality", value="production",
                                   description="Production-ready with error handling"),
                ClarificationOption(category="quality", value="robust",
                                   description="Well-tested and documented"),
                ClarificationOption(category="quality", value="simple",
                                   description="Simple working example"),
            ],
        },
        "writing": {
            "tone": [
                ClarificationOption(category="tone", value="formal",
                                   description="Professional, formal"),
                ClarificationOption(category="tone", value="casual",
                                   description="Conversational, friendly"),
                ClarificationOption(category="tone", value="creative",
                                   description="Imaginative, artistic"),
                ClarificationOption(category="tone", value="technical",
                                   description="Expert, specialized language"),
            ],
            "audience": [
                ClarificationOption(category="audience", value="beginner",
                                   description="New to the topic"),
                ClarificationOption(category="audience", value="intermediate",
                                   description="Some knowledge required"),
                ClarificationOption(category="audience", value="expert",
                                   description="Advanced knowledge"),
                ClarificationOption(category="audience", value="general",
                                   description="General audience"),
            ],
            "format": [
                ClarificationOption(category="format", value="article",
                                   description="Long-form article"),
                ClarificationOption(category="format", value="blog",
                                   description="Blog post style"),
                ClarificationOption(category="format", value="email",
                                   description="Email format"),
                ClarificationOption(category="format", value="script",
                                   description="Dialogue/script"),
            ],
        }
    }
    
    def __init__(self):
        self.gap_keywords = {
            "missing_style": ["old", "young", "big", "small", "cool", "sad", "happy"],
            "missing_quality": ["good", "nice", "better", "amazing", "awesome"],
            "missing_setting": ["place", "scene", "location", "background"],
            "vague_subjects": ["thing", "stuff", "something", "it", "that thing"],
            "vague_actions": ["do", "make", "give", "show", "tell"],
        }
    
    def clarify_prompt(self, request: ClarifierRequest) -> ClarificationResult:
        """
        Analyze a prompt and identify gaps that need clarification.
        """
        text = request.text
        
        # Detect intent/task type
        task_type = self._detect_task_type(text)
        
        # Find gaps in the prompt
        gaps = self._detect_gaps(text, task_type)
        missing_info = self._identify_missing_information(text, task_type)
        
        # Generate clarification questions
        questions = self._generate_questions(text, gaps, task_type)
        
        # Get suggested options
        suggested_categories = self._get_suggested_options(task_type, gaps)
        
        # Calculate clarity score
        clarity_score = self._calculate_clarity_score(text, gaps, len(missing_info))
        
        # Generate recommendations
        recommendations = self._generate_recommendations(gaps, clarity_score)
        
        return ClarificationResult(
            original_prompt=text,
            detected_gaps=gaps,
            missing_information=missing_info,
            questions=questions,
            suggested_categories=suggested_categories,
            clarity_score=clarity_score,
            recommendations=recommendations
        )
    
    def _detect_task_type(self, text: str) -> str:
        """Detect what type of task the prompt is for."""
        text_lower = text.lower()
        
        # Image generation keywords
        if any(kw in text_lower for kw in ["image", "picture", "photo", "draw", "paint", "create image", "generate image"]):
            return "image_generation"
        
        # Code generation keywords
        if any(kw in text_lower for kw in ["code", "function", "script", "write program", "create function"]):
            return "code_generation"
        
        # Writing keywords
        if any(kw in text_lower for kw in ["write", "article", "essay", "story", "blog", "content"]):
            return "writing"
        
        # Analysis/explanation keywords
        if any(kw in text_lower for kw in ["analyze", "explain", "analyze", "why", "how", "describe"]):
            return "analysis"
        
        return "general"
    
    def _detect_gaps(self, text: str, task_type: str) -> List[str]:
        """Detect what information is missing or vague."""
        gaps = []
        text_lower = text.lower()
        words = text.split()
        
        # Check for vague adjectives
        for vague in self.gap_keywords["missing_quality"]:
            if vague in text_lower:
                gaps.append("vague_quality")
                break
        
        # Check for vague subjects
        for vague in self.gap_keywords["vague_subjects"]:
            if vague in text_lower:
                gaps.append("unclear_subject")
                break
        
        # Check for vague actions
        for vague in self.gap_keywords["vague_actions"]:
            if vague in text_lower:
                gaps.append("vague_action")
                break
        
        # Task-specific gap detection
        if task_type == "image_generation":
            if not any(style in text_lower for style in ["realistic", "illustration", "painting", "photo", "render"]):
                gaps.append("missing_style")
            if not any(mood in text_lower for mood in ["dramatic", "calm", "vibrant", "dark", "ethereal"]):
                gaps.append("missing_mood")
            if not any(q in text_lower for q in ["4k", "8k", "hd", "detailed", "high quality"]):
                gaps.append("missing_quality_spec")
        
        elif task_type == "code_generation":
            if not any(lang in text_lower for lang in ["python", "javascript", "java", "c#"]):
                gaps.append("missing_language")
            if not any(q in text_lower for q in ["production", "robust", "simple", "tested"]):
                gaps.append("missing_quality_spec")
        
        elif task_type == "writing":
            if not any(tone in text_lower for tone in ["formal", "casual", "creative", "technical"]):
                gaps.append("missing_tone")
            if not any(aud in text_lower for aud in ["beginner", "expert", "general", "audience"]):
                gaps.append("missing_audience_definition")
        
        return list(set(gaps))  # Remove duplicates
    
    def _identify_missing_information(self, text: str, task_type: str) -> List[str]:
        """Identify specific information that would improve the prompt."""
        missing = []
        text_lower = text.lower()
        
        if task_type == "image_generation":
            if len(text.split()) < 5:
                missing.append("More descriptive details about the subject")
            missing.append("Specific art style or format")
            missing.append("Mood, atmosphere, or lighting preference")
            missing.append("Quality/resolution preference")
            if "where" not in text_lower and "background" not in text_lower:
                missing.append("Setting or background context")
        
        elif task_type == "code_generation":
            missing.append("Programming language preference")
            missing.append("Code style or paradigm (OOP, functional, etc.)")
            missing.append("Performance requirements")
            missing.append("Error handling expectations")
        
        elif task_type == "writing":
            missing.append("Intended tone or voice")
            missing.append("Target audience level")
            missing.append("Desired format or length")
        
        return missing
    
    def _generate_questions(self, text: str, gaps: List[str], task_type: str) -> List[ClarificationQuestion]:
        """Generate clarification questions based on detected gaps."""
        questions = []
        
        if "missing_style" in gaps:
            questions.append(ClarificationQuestion(
                question="What visual style do you prefer?",
                category="style",
                options=["Photorealistic", "Illustration", "Painting", "Sketch", "3D Render"]
            ))
        
        if "missing_mood" in gaps:
            questions.append(ClarificationQuestion(
                question="What mood or atmosphere?",
                category="mood",
                options=["Dramatic", "Calm", "Vibrant", "Dark", "Ethereal"]
            ))
        
        if "missing_quality_spec" in gaps:
            questions.append(ClarificationQuestion(
                question="What quality level?",
                category="quality",
                options=["4K HD", "8K Ultra HD", "Standard HD", "Quick Sketch"]
            ))
        
        if task_type == "image_generation" and "setting" not in text.lower():
            questions.append(ClarificationQuestion(
                question="Where is this scene set?",
                category="setting",
                options=["Indoor", "Outdoor", "Studio", "Nature", "Urban", "No specific setting"]
            ))
        
        if "missing_language" in gaps:
            questions.append(ClarificationQuestion(
                question="What programming language?",
                category="language",
                options=["Python", "JavaScript", "Java", "C#", "SQL"]
            ))
        
        if "missing_tone" in gaps:
            questions.append(ClarificationQuestion(
                question="What tone?",
                category="tone",
                options=["Formal", "Casual", "Creative", "Technical"]
            ))
        
        return questions
    
    def _get_suggested_options(self, task_type: str, gaps: List[str]) -> Dict:
        """Return suggested options for filling gaps."""
        categories = self.CLARIFICATION_CATEGORIES.get(task_type, {})
        
        # Filter to only relevant categories based on gaps
        relevant = {}
        for category, options in categories.items():
            relevant[category] = options
        
        return relevant
    
    def _calculate_clarity_score(self, text: str, gaps: List[str], missing_count: int) -> float:
        """Calculate a clarity score 0-100."""
        # Base score from word count (more words = more detail)
        word_count = len(text.split())
        base_score = min(word_count * 4, 50)  # Max 50 from word count
        
        # Subtract for gaps
        gap_penalty = len(gaps) * 10
        
        # Subtract for missing information
        missing_penalty = min(missing_count * 5, 30)
        
        # Final score
        score = base_score - gap_penalty - missing_penalty
        return max(10, min(100, score))  # Clamp 10-100
    
    def _generate_recommendations(self, gaps: List[str], clarity_score: float) -> List[str]:
        """Generate recommendations for improvement."""
        recommendations = []
        
        if clarity_score < 40:
            recommendations.append("🔴 This prompt is very vague. Please provide specific details.")
        elif clarity_score < 60:
            recommendations.append("🟡 This prompt could be more specific. Consider the options above.")
        else:
            recommendations.append("🟢 This prompt is reasonably clear. Minor clarifications may help.")
        
        if "unclear_subject" in gaps:
            recommendations.append("Be more specific about the main subject")
        
        if "vague_quality" in gaps:
            recommendations.append("Define what 'good' or 'better' means to you specifically")
        
        if "missing_style" in gaps:
            recommendations.append("Specify the artistic style or visual format")
        
        return recommendations
