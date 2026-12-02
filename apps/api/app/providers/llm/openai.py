from openai import AsyncOpenAI, OpenAIError
from pydantic import SecretStr

from app.providers.llm.base import LLMProvider, LLMProviderError


class OpenAILLMProvider(LLMProvider):
    """Async text generation provider using the OpenAI Responses API."""

    def __init__(
        self,
        *,
        api_key: SecretStr,
        model: str,
        timeout_seconds: float = 30,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")

        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    async def generate(
        self,
        *,
        instructions: str,
        prompt: str,
        max_output_tokens: int,
    ) -> str:
        if not instructions.strip():
            raise ValueError("instructions must not be empty")

        if not prompt.strip():
            raise ValueError("prompt must not be empty")

        if max_output_tokens <= 0:
            raise ValueError("max_output_tokens must be positive")

        try:
            async with AsyncOpenAI(
                api_key=self.api_key.get_secret_value(),
                timeout=self.timeout_seconds,
                max_retries=0,
            ) as client:
                response = await client.responses.create(
                    model=self.model,
                    instructions=instructions,
                    input=prompt,
                    max_output_tokens=max_output_tokens,
                )

        except OpenAIError:
            raise LLMProviderError(
                "The OpenAI text generation request failed."
            ) from None

        output_text = getattr(response, "output_text", None)

        if not isinstance(output_text, str) or not output_text.strip():
            raise LLMProviderError(
                "The OpenAI provider returned an empty or invalid response."
            )

        return output_text.strip()
