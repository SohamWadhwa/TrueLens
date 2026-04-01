"""Gemini LLM client wrapper."""

import json
from typing import TypeVar, Type
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import get_settings

T = TypeVar("T", bound=BaseModel)


class GeminiClient:
    """Client for Google Gemini API using LangChain."""

    def __init__(self):
        settings = get_settings()
        self.model = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0.1,  # Low temperature for factual tasks
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> str:
        """Generate text response from Gemini."""
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        response = await self.model.ainvoke(messages)
        return response.content

    async def generate_structured(
        self,
        prompt: str,
        output_schema: Type[T],
        system_prompt: str | None = None,
    ) -> T:
        """Generate structured output matching a Pydantic schema."""
        schema_json = json.dumps(output_schema.model_json_schema(), indent=2)

        full_system_prompt = f"""You are a helpful assistant that always responds with valid JSON matching the specified schema.

Output Schema:
{schema_json}

IMPORTANT: Your response must be ONLY valid JSON that matches this schema. No additional text, explanations, or markdown formatting."""

        if system_prompt:
            full_system_prompt = f"{system_prompt}\n\n{full_system_prompt}"

        messages = [
            SystemMessage(content=full_system_prompt),
            HumanMessage(content=prompt),
        ]

        response = await self.model.ainvoke(messages)
        content = response.content

        # Clean up response if it has markdown code blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        # Parse and validate with Pydantic
        data = json.loads(content.strip())
        return output_schema.model_validate(data)


# Global client instance
_client: GeminiClient | None = None


def get_gemini_client() -> GeminiClient:
    """Get or create Gemini client instance."""
    global _client
    if _client is None:
        _client = GeminiClient()
    return _client
