"""
AI Provider Abstraction Layer
Supports multiple AI providers with automatic failover
"""
import requests
import time
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    """Custom exception for AI provider errors"""
    pass


class BaseAIProvider:
    """Base class for AI providers"""
    
    def __init__(self, api_key, model, timeout=30):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
    
    def get_headers(self):
        raise NotImplementedError
    
    def format_messages(self, messages):
        raise NotImplementedError
    
    def parse_response(self, response):
        raise NotImplementedError
    
    def call_api(self, messages, system_prompt=None):
        raise NotImplementedError


class GrokProvider(BaseAIProvider):
    """Grok (xAI) API Provider"""
    
    API_URL = "https://api.x.ai/v1/chat/completions"
    
    def __init__(self, api_key, model='grok-2', timeout=30):
        super().__init__(api_key, model, timeout)
    
    def get_headers(self):
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
    
    def format_messages(self, messages, system_prompt=None):
        formatted = []
        if system_prompt:
            formatted.append({"role": "system", "content": system_prompt})
        formatted.extend(messages)
        return formatted
    
    def parse_response(self, response_json):
        try:
            return response_json['choices'][0]['message']['content']
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse Grok response: {e}")
            raise AIProviderError("Invalid response format from Grok API")
    
    def call_api(self, messages, system_prompt=None):
        start_time = time.time()
        
        headers = self.get_headers()
        payload = {
            "model": self.model,
            "messages": self.format_messages(messages, system_prompt),
            "stream": False
        }
        
        logger.info(f"Grok API call - Model: {self.model}, Messages: {len(messages)}")
        
        try:
            response = requests.post(
                self.API_URL,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            
            elapsed = time.time() - start_time
            logger.info(f"Grok API response - Status: {response.status_code}, Time: {elapsed:.2f}s")
            
            if response.status_code != 200:
                error_body = response.text
                logger.error(f"Grok API error {response.status_code}: {error_body}")
                
                # Detect specific errors
                if "model not found" in error_body.lower():
                    raise AIProviderError(f"Model '{self.model}' not available. Try: grok-2, grok-2-latest")
                elif "insufficient" in error_body.lower() or "credits" in error_body.lower():
                    raise AIProviderError("Grok API: Insufficient credits or billing issue")
                elif "unauthorized" in error_body.lower() or response.status_code == 401:
                    raise AIProviderError("Grok API: Invalid API key")
                else:
                    raise AIProviderError(f"Grok API error {response.status_code}")
            
            result = response.json()
            content = self.parse_response(result)
            return content
            
        except requests.exceptions.Timeout:
            logger.error("Grok API timeout")
            raise AIProviderError("Grok API request timeout")
        except requests.exceptions.RequestException as e:
            logger.error(f"Grok API request failed: {e}")
            raise AIProviderError(f"Grok API connection failed: {str(e)}")


class DeepSeekProvider(BaseAIProvider):
    """DeepSeek API Provider"""
    
    API_URL = "https://api.deepseek.com/chat/completions"
    
    def __init__(self, api_key, model='deepseek-chat', timeout=30):
        super().__init__(api_key, model, timeout)
    
    def get_headers(self):
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
    
    def format_messages(self, messages, system_prompt=None):
        formatted = []
        if system_prompt:
            formatted.append({"role": "system", "content": system_prompt})
        formatted.extend(messages)
        return formatted
    
    def parse_response(self, response_json):
        try:
            return response_json['choices'][0]['message']['content']
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse DeepSeek response: {e}")
            raise AIProviderError("Invalid response format from DeepSeek API")
    
    def call_api(self, messages, system_prompt=None):
        start_time = time.time()
        
        headers = self.get_headers()
        payload = {
            "model": self.model,
            "messages": self.format_messages(messages, system_prompt),
            "stream": False
        }
        
        logger.info(f"DeepSeek API call - Model: {self.model}, Messages: {len(messages)}")
        
        try:
            response = requests.post(
                self.API_URL,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            
            elapsed = time.time() - start_time
            logger.info(f"DeepSeek API response - Status: {response.status_code}, Time: {elapsed:.2f}s")
            
            if response.status_code != 200:
                error_body = response.text
                logger.error(f"DeepSeek API error {response.status_code}: {error_body}")
                
                if "insufficient" in error_body.lower() or "balance" in error_body.lower():
                    raise AIProviderError("DeepSeek API: Insufficient balance")
                elif "unauthorized" in error_body.lower() or response.status_code == 401:
                    raise AIProviderError("DeepSeek API: Invalid API key")
                else:
                    raise AIProviderError(f"DeepSeek API error {response.status_code}")
            
            result = response.json()
            content = self.parse_response(result)
            return content
            
        except requests.exceptions.Timeout:
            logger.error("DeepSeek API timeout")
            raise AIProviderError("DeepSeek API request timeout")
        except requests.exceptions.RequestException as e:
            logger.error(f"DeepSeek API request failed: {e}")
            raise AIProviderError(f"DeepSeek API connection failed: {str(e)}")


class AIProviderManager:
    """Manages AI providers with failover support"""
    
    def __init__(self):
        self.providers = {}
        self.active_provider = None
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize all configured providers"""
        # Grok
        grok_key = getattr(settings, 'GROK_API_KEY', None)
        if grok_key:
            grok_model = getattr(settings, 'NEBULA_MODEL', 'grok-2')
            self.providers['grok'] = GrokProvider(grok_key, grok_model)
            logger.info("Grok provider initialized")
        
        # DeepSeek
        deepseek_key = getattr(settings, 'DEEPSEEK_API_KEY', None)
        if deepseek_key:
            self.providers['deepseek'] = DeepSeekProvider(deepseek_key)
            logger.info("DeepSeek provider initialized")
        
        # Set active provider
        preferred = getattr(settings, 'AI_SERVICE', 'deepseek')
        if preferred in self.providers:
            self.active_provider = preferred
        elif self.providers:
            self.active_provider = list(self.providers.keys())[0]
        
        logger.info(f"Active AI provider: {self.active_provider}")
    
    def get_provider(self, name=None):
        """Get a specific provider"""
        if name:
            return self.providers.get(name)
        return self.providers.get(self.active_provider)
    
    def call_with_failover(self, messages, system_prompt=None):
        """Call AI with automatic failover"""
        if not self.providers:
            raise AIProviderError("No AI providers configured")
        
        # Try active provider first
        providers_to_try = [self.active_provider]
        providers_to_try.extend([p for p in self.providers.keys() if p != self.active_provider])
        
        last_error = None
        for provider_name in providers_to_try:
            provider = self.providers.get(provider_name)
            if not provider:
                continue
            
            try:
                logger.info(f"Trying provider: {provider_name}")
                content = provider.call_api(messages, system_prompt)
                # Update active provider on success
                self.active_provider = provider_name
                return content, provider_name
            except AIProviderError as e:
                logger.warning(f"Provider {provider_name} failed: {e}")
                last_error = e
                continue
        
        raise last_error or AIProviderError("All AI providers failed")
    
    def health_check(self):
        """Check health of all providers"""
        health = {}
        for name, provider in self.providers.items():
            try:
                # Simple test call
                test_messages = [{"role": "user", "content": "Hi"}]
                provider.call_api(test_messages, "You are a test assistant")
                health[name] = "connected"
            except Exception as e:
                health[name] = f"error: {str(e)[:50]}"
        
        health['active_provider'] = self.active_provider
        return health


# Global instance
_provider_manager = None

def get_provider_manager():
    """Get or create provider manager singleton"""
    global _provider_manager
    if _provider_manager is None:
        _provider_manager = AIProviderManager()
    return _provider_manager
