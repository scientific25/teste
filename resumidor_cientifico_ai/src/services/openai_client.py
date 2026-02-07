import os
from typing import Optional
from openai import OpenAI


class OpenAIClient:
    def __init__(self, api_key: Optional[str] = None):
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY não configurada.")
        self.client = OpenAI(api_key=api_key)

    def generate(self, prompt: str, model: str, reasoning_effort: str) -> str:
        response = self.client.responses.create(
            model=model,
            reasoning={"effort": reasoning_effort},
            input=prompt,
        )
        if hasattr(response, "output_text"):
            return response.output_text
        output = response.output[0]
        return output.get("content", [{}])[0].get("text", "")
