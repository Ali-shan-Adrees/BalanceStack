"""
AI Provider Abstraction Layer - Backward compatibility shim.
All providers now live in ai_engine/services/ai_provider.py
"""
from .services.ai_provider import (
    BaseAIProvider,
    GroqProvider,
    OllamaProvider,
    AIProviderError,
    AIService,
    get_ai_service,
)


class GrokProvider:
    """Deprecated: Use GroqProvider instead"""
    pass


class DeepSeekProvider:
    """Deprecated: Removed - use GroqProvider or OllamaProvider"""
    pass
