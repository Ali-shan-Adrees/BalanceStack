"""
AI Provider Service Layer - Groq (Primary) + Ollama (Fallback)
Clean architecture for production ERP systems.
"""
import re
import json
import time
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    """Custom exception for AI provider errors"""
    pass


class BaseAIProvider:
    """Base class for all AI providers"""

    def __init__(self, model, timeout=30):
        self.model = model
        self.timeout = timeout

    def call_api(self, messages, system_prompt=None):
        raise NotImplementedError

    def check_availability(self):
        raise NotImplementedError


class GroqProvider(BaseAIProvider):
    """Groq API Provider (Free Tier) - Primary"""

    API_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key, model="llama3-8b-8192", timeout=30):
        super().__init__(model, timeout)
        self.api_key = api_key

    def call_api(self, messages, system_prompt=None):
        if not self.api_key:
            raise AIProviderError("Groq API key not configured")

        start_time = time.time()

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        payload = {
            "model": self.model,
            "messages": formatted_messages,
            "temperature": 0.7,
            "max_tokens": 2048
        }

        logger.info(f"Groq API call - Model: {self.model}, Messages: {len(messages)}")

        try:
            response = requests.post(
                self.API_URL,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )

            elapsed = time.time() - start_time
            logger.info(f"Groq API response - Status: {response.status_code}, Time: {elapsed:.2f}s")

            if response.status_code == 401:
                raise AIProviderError("Groq API: Invalid API key")
            elif response.status_code == 429:
                raise AIProviderError("Groq API: Rate limit exceeded")
            elif response.status_code != 200:
                error_body = response.text
                logger.error(f"Groq API error {response.status_code}: {error_body}")
                raise AIProviderError(f"Groq API error {response.status_code}")

            result = response.json()
            content = result["choices"][0]["message"]["content"]
            return content

        except requests.exceptions.Timeout:
            logger.error("Groq API timeout")
            raise AIProviderError("Groq API request timeout")
        except requests.exceptions.RequestException as e:
            logger.error(f"Groq API connection failed: {e}")
            raise AIProviderError(f"Groq API connection failed: {str(e)}")
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse Groq response: {e}")
            raise AIProviderError("Invalid response format from Groq API")

    def check_availability(self):
        if not self.api_key:
            return False
        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            response = requests.get(
                "https://api.groq.com/openai/v1/models",
                headers=headers,
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False


class OllamaProvider(BaseAIProvider):
    """Ollama Local Provider (Offline AI) - Fallback"""

    API_URL = "http://localhost:11434/api/generate"

    def __init__(self, model="llama3", timeout=60):
        super().__init__(model, timeout)

    def call_api(self, messages, system_prompt=None):
        start_time = time.time()

        prompt = ""
        if system_prompt:
            prompt += f"{system_prompt}\n\n"
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                prompt += f"User: {content}\n"
            elif role == "assistant":
                prompt += f"Assistant: {content}\n"

        prompt += "Assistant: "

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 2048
            }
        }

        logger.info(f"Ollama API call - Model: {self.model}")

        try:
            response = requests.post(
                self.API_URL,
                json=payload,
                timeout=self.timeout
            )

            elapsed = time.time() - start_time
            logger.info(f"Ollama API response - Status: {response.status_code}, Time: {elapsed:.2f}s")

            if response.status_code != 200:
                logger.error(f"Ollama API error {response.status_code}: {response.text}")
                raise AIProviderError(f"Ollama API error {response.status_code}")

            result = response.json()
            content = result.get("response", "").strip()
            if not content:
                raise AIProviderError("Empty response from Ollama")
            return content

        except requests.exceptions.ConnectionError:
            logger.error("Ollama not running (localhost:11434)")
            raise AIProviderError("Ollama not available - is it running?")
        except requests.exceptions.Timeout:
            logger.error("Ollama API timeout")
            raise AIProviderError("Ollama request timeout")
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama connection failed: {e}")
            raise AIProviderError(f"Ollama connection failed: {str(e)}")
        except (KeyError, ValueError) as e:
            logger.error(f"Failed to parse Ollama response: {e}")
            raise AIProviderError("Invalid response format from Ollama")

    def check_availability(self):
        try:
            response = requests.get(
                "http://localhost:11434/api/tags",
                timeout=3
            )
            return response.status_code == 200
        except Exception:
            return False


class AIService:
    """
    Main AI orchestrator with fallback logic.
    Tries Groq first, falls back to Ollama if Groq fails.
    """

    def __init__(self):
        self.groq_provider = None
        self.ollama_provider = None
        self._initialize_providers()

    def _initialize_providers(self):
        groq_key = getattr(settings, 'GROQ_API_KEY', None)
        if groq_key:
            groq_model = getattr(settings, 'GROQ_MODEL', 'llama3-8b-8192')
            groq_timeout = getattr(settings, 'AI_TIMEOUT', 30)
            self.groq_provider = GroqProvider(groq_key, groq_model, groq_timeout)
            logger.info("Groq provider initialized")
        else:
            logger.info("Groq provider skipped - no API key configured")

        ollama_model = getattr(settings, 'OLLAMA_MODEL', 'llama3')
        ollama_timeout = getattr(settings, 'AI_TIMEOUT', 30)
        self.ollama_provider = OllamaProvider(ollama_model, ollama_timeout)
        logger.info("Ollama provider initialized")

        if self.groq_provider:
            logger.info("Active AI provider: groq (with ollama fallback)")
        else:
            logger.info("Active AI provider: ollama (groq not configured)")

    def chat(self, messages, system_prompt=None):
        """
        Get AI response with automatic failover.
        Returns: {"content": str, "provider": str} or {"error": str, "provider": "none"}
        """
        start_time = time.time()

        if self.groq_provider:
            try:
                logger.info("Trying Groq provider")
                content = self.groq_provider.call_api(messages, system_prompt)
                elapsed = time.time() - start_time
                logger.info(f"Groq success - {len(content)} chars in {elapsed:.2f}s")
                return {"content": content, "provider": "groq"}
            except AIProviderError as e:
                logger.warning(f"Groq failed, falling back to Ollama: {e}")

        if self.ollama_provider:
            try:
                logger.info("Trying Ollama provider")
                content = self.ollama_provider.call_api(messages, system_prompt)
                elapsed = time.time() - start_time
                logger.info(f"Ollama success - {len(content)} chars in {elapsed:.2f}s")
                return {"content": content, "provider": "ollama"}
            except AIProviderError as e:
                logger.error(f"Ollama failed: {e}")

        elapsed = time.time() - start_time
        logger.error(f"All AI providers failed after {elapsed:.2f}s")
        return {"error": "All AI providers unavailable", "provider": "none"}

    def health_check(self):
        """Check availability of all providers"""
        health = {}

        if self.groq_provider:
            health["groq"] = "available" if self.groq_provider.check_availability() else "unavailable"
        else:
            health["groq"] = "not_configured"

        if self.ollama_provider:
            health["ollama"] = "available" if self.ollama_provider.check_availability() else "unavailable"
        else:
            health["ollama"] = "unavailable"

        if self.groq_provider and health["groq"] == "available":
            health["active"] = "groq"
        elif health["ollama"] == "available":
            health["active"] = "ollama"
        else:
            health["active"] = "none"

        return health


_ai_service = None


def get_ai_service():
    """Get or create AIService singleton"""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service


def reset_ai_service():
    """Reset singleton (useful for testing)"""
    global _ai_service
    _ai_service = None
