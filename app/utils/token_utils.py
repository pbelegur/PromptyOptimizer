import tiktoken
from typing import List, Dict


class TokenCounter:
    """Utility class for counting and managing tokens"""
    
    def __init__(self, model: str = "gpt-3.5-turbo"):
        """
        Initialize token counter with specified model.
        
        Args:
            model: Model name (gpt-3.5-turbo, gpt-4, text-davinci-003, etc.)
        """
        try:
            self.encoding = tiktoken.encoding_for_model(model)
            self.model = model
        except KeyError:
            # Fallback to cl100k_base if model not found
            self.encoding = tiktoken.get_encoding("cl100k_base")
            self.model = "gpt-3.5-turbo"
    
    def count_tokens(self, text: str) -> int:
        """
        Count the number of tokens in the given text.
        
        Args:
            text: The text to count tokens for
            
        Returns:
            Number of tokens
        """
        try:
            tokens = self.encoding.encode(text)
            return len(tokens)
        except Exception as e:
            print(f"Error counting tokens: {e}")
            # Fallback: rough estimate (1 token ≈ 4 characters)
            return len(text) // 4
    
    def encode_text(self, text: str) -> List[int]:
        """
        Encode text to token IDs.
        
        Args:
            text: The text to encode
            
        Returns:
            List of token IDs
        """
        return self.encoding.encode(text)
    
    def decode_tokens(self, tokens: List[int]) -> str:
        """
        Decode token IDs back to text.
        
        Args:
            tokens: List of token IDs
            
        Returns:
            Decoded text
        """
        return self.encoding.decode(tokens)
    
    def get_token_details(self, text: str) -> Dict:
        """
        Get detailed token information.
        
        Args:
            text: The text to analyze
            
        Returns:
            Dictionary with token details
        """
        tokens = self.encoding.encode(text)
        return {
            "total_tokens": len(tokens),
            "model": self.model,
            "approximate_cost_usd_input": len(tokens) * 0.0005 / 1000,  # Rough estimate
            "characters": len(text),
            "words": len(text.split()),
        }


def estimate_prompt_cost(token_count: int, model: str = "gpt-3.5-turbo") -> float:
    """
    Estimate cost for token count.
    
    Args:
        token_count: Number of tokens
        model: Model being used
        
    Returns:
        Estimated cost in USD
    """
    # Pricing per 1K tokens (as of 2024)
    pricing = {
        "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    }
    
    price = pricing.get(model, {"input": 0.001})
    return (token_count / 1000) * price.get("input", 0.001)
