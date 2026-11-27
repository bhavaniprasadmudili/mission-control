"""Provider-neutral LLM layer with fallback chain. Stdlib only (urllib)."""
import json
import re
import urllib.error
import urllib.request
from typing import Callable


class LLMError(RuntimeError):
    pass


def _post(url: str, payload: dict, headers: dict, timeout: int = 40) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **headers}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise LLMError(f"HTTP {e.code}") from e
    except Exception as e:  # network, timeout, bad json
        raise LLMError(type(e).__name__) from e


class Provider:
    name = "base"

    def generate(self, prompt: str, system: str = "") -> str:
        raise NotImplementedError


class Gemini(Provider):
    name = "gemini"

    def __init__(self, key: str, model: str):
        self.key, self.model = key, model

    def generate(self, prompt, system=""):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.7},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        data = _post(url, body, {"x-goog-api-key": self.key})
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            raise LLMError("bad gemini response") from e


class OpenAICompat(Provider):
    """Groq, OpenRouter, Ollama (/v1) all speak this."""

    def __init__(self, name: str, base_url: str, key: str, model: str):
        self.name, self.base, self.key, self.model = name, base_url.rstrip("/"), key, model

    def generate(self, prompt, system=""):
        msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        data = _post(f"{self.base}/chat/completions", {"model": self.model, "messages": msgs, "temperature": 0.7}, headers)
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise LLMError("bad response") from e


def extract_json(text: str):
    """Parse JSON even if the model wrapped it in ```json fences or added chatter."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            raise LLMError("no JSON found")
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError as e:
            raise LLMError("invalid JSON") from e


class Router:
    def __init__(self, providers: list[Provider]):
        self.providers = providers

    def generate_json(self, prompt: str, validate: Callable, system: str = ""):
        """Try each provider; each gets 2 attempts if output fails validation. -> (provider_name, validated)."""
        errors = []
        for p in self.providers:
            for _ in range(2):
                try:
                    return p.name, validate(extract_json(p.generate(prompt, system)))
                except Exception as e:  # LLMError / ValueError / validation
                    errors.append(f"{p.name}: {e}")
                    if isinstance(e, LLMError) and str(e).startswith("HTTP"):
                        break  # rate-limited/auth: don't retry same provider
        raise LLMError("; ".join(errors) or "no providers configured")


def build_router(settings) -> Router:
    chain: list[Provider] = []
    for name in [n.strip() for n in settings.llm_providers.split(",") if n.strip()]:
        if name == "gemini" and settings.llm_api_key:
            chain.append(Gemini(settings.llm_api_key, settings.gemini_model))
        elif name == "groq" and settings.groq_api_key:
            chain.append(OpenAICompat("groq", "https://api.groq.com/openai/v1", settings.groq_api_key, settings.groq_model))
        elif name == "openrouter" and settings.openrouter_api_key:
            chain.append(OpenAICompat("openrouter", "https://openrouter.ai/api/v1", settings.openrouter_api_key, settings.openrouter_model))
        elif name == "ollama" and settings.ollama_url:
            # local only; failing fast when Ollama isn't running is fine (falls to template plan)
            chain.append(OpenAICompat("ollama", settings.ollama_url + "/v1", "", settings.ollama_model))
    return Router(chain)
