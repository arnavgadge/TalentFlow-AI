"""
Base agent class — wraps Google Gemini for agent invocations.
All agents use Gemini's function-calling API via the google-generativeai SDK.
"""
import json
from typing import Any, Dict, Optional
from app.core.config import settings

try:
    import google.generativeai as genai
    genai.configure(api_key=settings.GOOGLE_API_KEY)
    HAS_GEMINI = True
except Exception:
    HAS_GEMINI = False

GEMINI_MODEL = "gemini-1.5-pro"


class BaseAgent:
    """Thin wrapper around Gemini for structured AI agent calls."""

    name: str = "BaseAgent"
    description: str = ""

    def __init__(self, system_prompt: str = ""):
        self.system_prompt = system_prompt
        self._model = None

    def _get_model(self):
        if not HAS_GEMINI:
            return None
        if self._model is None:
            self._model = genai.GenerativeModel(
                model_name=GEMINI_MODEL,
                system_instruction=self.system_prompt,
            )
        return self._model

    async def generate(self, prompt: str, temperature: float = 0.3) -> str:
        """Generate a text response from the agent."""
        model = self._get_model()
        if not model:
            return json.dumps({"error": "Gemini not configured. Set GOOGLE_API_KEY."})
        try:
            generation_config = genai.GenerationConfig(temperature=temperature)
            response = model.generate_content(prompt, generation_config=generation_config)
            return response.text
        except Exception as e:
            return json.dumps({"error": str(e)})

    async def generate_json(self, prompt: str, temperature: float = 0.2) -> Dict[str, Any]:
        """Generate and parse a JSON response."""
        full_prompt = prompt + "\n\nRespond ONLY with valid JSON. No markdown, no explanation."
        text = await self.generate(full_prompt, temperature)
        # Strip markdown fences if present
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"raw_response": text, "parse_error": True}
