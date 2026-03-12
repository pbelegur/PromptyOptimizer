import spacy
import re
from typing import List, Dict, Tuple
from sentence_transformers import SentenceTransformer
from app.utils.token_utils import TokenCounter
from models.prompt_model import Token, Entity, ParsedPrompt
import logging

logger = logging.getLogger(__name__)


class PromptParserService:
    """
    Main NLP engine for parsing and analyzing prompts.
    Handles tokenization, NER, intent detection, and semantic analysis.
    """
    
    def __init__(self):
        """Initialize the prompt parser with required models (lazy loading)."""
        self.nlp = None
        self.sentence_model = None
        self.token_counter = None
        self._models_loaded = False
    
    def _ensure_models_loaded(self):
        """Lazy load models on first use."""
        if self._models_loaded:
            return
        
        try:
            if self.token_counter is None:
                # Initialize token counter
                self.token_counter = TokenCounter()
            
            # Load spaCy model for NER and tokenization
            if self.nlp is None:
                try:
                    self.nlp = spacy.load("en_core_web_sm")
                    logger.info("✓ Loaded spaCy model: en_core_web_sm")
                except OSError:
                    logger.warning("spaCy model not found. Attempting to download...")
                    import subprocess
                    subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
                    self.nlp = spacy.load("en_core_web_sm")
            
            # Load sentence transformer for semantic embeddings
            if self.sentence_model is None:
                try:
                    self.sentence_model = SentenceTransformer("all-MiniLM-L6-v2")
                    logger.info("✓ Loaded sentence transformer: all-MiniLM-L6-v2")
                except Exception as e:
                    logger.warning(f"Could not load sentence transformer: {e}")
                    self.sentence_model = None
            
            self._models_loaded = True
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            raise
    
    def parse_prompt(
        self, 
        text: str, 
        analyze_semantics: bool = False,
        extract_entities: bool = True
    ) -> ParsedPrompt:
        """
        Parse a prompt and extract all relevant information.
        
        Args:
            text: The prompt text to parse
            analyze_semantics: Whether to compute semantic embeddings
            extract_entities: Whether to extract named entities
            
        Returns:
            ParsedPrompt object with all analysis
        """
        # Ensure models are loaded
        self._ensure_models_loaded()
        
        # Process with spaCy
        doc = self.nlp(text)
        
        # Extract tokens
        tokens = self._extract_tokens(doc)
        
        # Extract entities
        entities = self._extract_entities(doc) if extract_entities else []
        
        # Extract keywords
        keywords = self._extract_keywords(doc)
        
        # Detect intent
        intent = self._detect_intent(text, doc)
        
        # Count tokens
        token_count = self.token_counter.count_tokens(text)
        
        # Analyze semantics if requested
        semantic_vector = None
        if analyze_semantics and self.sentence_model:
            semantic_vector = self.sentence_model.encode(text).tolist()
        
        # Create ParsedPrompt
        parsed = ParsedPrompt(
            original_text=text,
            tokens=tokens,
            entities=entities,
            intent=intent,
            keywords=keywords,
            token_count=token_count,
            semantic_vector=semantic_vector,
            metadata={
                "language": "en",
                "sentence_count": len(list(doc.sents)),
                "character_count": len(text),
                "word_count": len(text.split()),
            }
        )
        
        return parsed
    
    def _extract_tokens(self, doc) -> List[Token]:
        """Extract and tokenize the document."""
        tokens = []
        for i, token in enumerate(doc):
            tokens.append(Token(
                text=token.text,
                token_id=i,
                position=token.idx,
                is_entity=token.ent_type_ != ""
            ))
        return tokens
    
    def _extract_entities(self, doc) -> List[Entity]:
        """Extract named entities using spaCy NER."""
        entities = []
        for ent in doc.ents:
            entities.append(Entity(
                text=ent.text,
                label=ent.label_,
                start=ent.start_char,
                end=ent.end_char,
                confidence=0.95  # spaCy doesn't provide confidence scores by default
            ))
        return entities
    
    def _extract_keywords(self, doc) -> List[str]:
        """Extract important keywords from the text."""
        keywords = []
        
        # Extract nouns and proper nouns (simple keyword detection)
        for token in doc:
            if token.pos_ in ["NOUN", "PROPN"] and not token.is_stop:
                keywords.append(token.text.lower())
        
        # Extract noun chunks as well
        for chunk in doc.noun_chunks:
            if len(chunk.text) > 2:  # Skip very short phrases
                keywords.append(chunk.text.lower())
        
        # Remove duplicates and return
        return list(set(keywords))[:10]  # Return top 10 keywords
    
    def _detect_intent(self, text: str, doc) -> str:
        """
        Detect the intent/purpose of the prompt.
        Uses pattern matching and verb analysis.
        """
        text_lower = text.lower()
        
        # Intent patterns
        intents = {
            "question": ["what", "how", "why", "when", "where", "who", "?"],
            "command": ["generate", "create", "write", "build", "make", "design", "develop"],
            "analysis": ["analyze", "evaluate", "assess", "examine", "compare", "review"],
            "explanation": ["explain", "describe", "clarify", "interpret", "define"],
            "brainstorm": ["brainstorm", "suggest", "ideas", "concepts", "think of"],
            "summarize": ["summarize", "summary", "brief", "outline", "recap"],
        }
        
        # Find matching intent
        for intent, keywords in intents.items():
            if any(kw in text_lower for kw in keywords):
                return intent
        
        # Check verb lemmas
        verbs = [token.lemma_ for token in doc if token.pos_ == "VERB"]
        if verbs:
            # If has a verb, it's likely a command or action
            if text_lower.endswith("?"):
                return "question"
            return "command"
        
        # Default to general
        return "general"
    
    def batch_parse(
        self,
        texts: List[str],
        analyze_semantics: bool = False
    ) -> List[ParsedPrompt]:
        """
        Parse multiple prompts in batch.
        
        Args:
            texts: List of prompt texts
            analyze_semantics: Whether to compute semantic embeddings
            
        Returns:
            List of ParsedPrompt objects
        """
        # Ensure models are loaded
        self._ensure_models_loaded()
        
        return [
            self.parse_prompt(text, analyze_semantics)
            for text in texts
        ]
    
    def get_prompt_statistics(self, text: str) -> Dict:
        """
        Get detailed statistics about a prompt.
        
        Args:
            text: The prompt text
            
        Returns:
            Dictionary with statistics
        """
        # Ensure models are loaded
        self._ensure_models_loaded()
        
        doc = self.nlp(text)
        token_count = self.token_counter.count_tokens(text)
        token_details = self.token_counter.get_token_details(text)
        
        return {
            "token_count": token_count,
            "word_count": len(text.split()),
            "character_count": len(text),
            "sentence_count": len(list(doc.sents)),
            "entity_count": len(doc.ents),
            "unique_entities": len(set([ent.label_ for ent in doc.ents])),
            "average_word_length": sum(len(token.text) for token in doc) / len(doc) if len(doc) > 0 else 0,
            "token_details": token_details,
        }


# Global instance
_parser_instance = None


def get_parser() -> PromptParserService:
    """Get or create the global parser instance."""
    global _parser_instance
    if _parser_instance is None:
        _parser_instance = PromptParserService()
    return _parser_instance
