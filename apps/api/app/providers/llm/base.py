from abc import ABC, abstractmethod


class LLMProviderError(Exception):
    """Raised when an LLM provider request fails safely."""


class LLMProvider(ABC):
    """Provider-independent interface for text generation."""

    @abstractmethod
    async def generate(
        self,
        *,
        instructions: str,
        prompt: str,
        max_output_tokens: int,
    ) -> str:
        """Generate text from instructions and a prompt."""
