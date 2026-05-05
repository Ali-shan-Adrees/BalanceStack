# AI Integration Architecture - BalanceStack ERP

## Overview
Complete AI integration with provider abstraction, automatic failover, and production-grade error handling.

## Features
- **Multi-provider support**: Grok (xAI) and DeepSeek APIs
- **Automatic failover**: If one provider fails, automatically tries the other
- **Health-check endpoint**: `/ai/health/` for monitoring
- **Comprehensive logging**: All API calls logged (no secrets exposed)
- **Frontend status indicator**: Shows active AI provider in real-time
- **PostgreSQL only**: Removed SQLite fallback for production compatibility
- **Configurable**: All settings via environment variables

## Configuration (.env)
```
# AI Service Selection
AI_SERVICE=deepseek  # or 'grok'

# API Keys
GROK_API_KEY=xai-your-key-here
DEEPSEEK_API_KEY=sk-your-key-here

# Optional Settings
NEBULA_MODEL=grok-2  # Grok model name
AI_TIMEOUT=30  # Request timeout in seconds
AI_MAX_RETRIES=2  # Max retry attempts
NEBULA_BOT_NAME=Nebula  # Bot display name
```

## Health Check Endpoint
**URL**: `/ai/health/`

**Response**:
```json
{
  "status": "ok",
  "providers": {
    "grok": "connected",
    "deepseek": "connected"
  },
  "active_provider": "deepseek",
  "config": {
    "grok_configured": true,
    "deepseek_configured": true,
    "preferred_service": "deepseek",
    "model": "grok-2"
  }
}
```

## AI Provider Architecture
```
providers.py - Base classes and provider implementations
├── BaseAIProvider (abstract)
├── GrokProvider
├── DeepSeekProvider
└── AIProviderManager (handles failover)
```

## Error Handling
- **Grok "Model not found"**: Now properly detected and reports available models
- **Insufficient credits**: Clean user-friendly error messages
- **Timeout handling**: Configurable timeouts with retry logic
- **Frontend**: No infinite spinners, proper error display

## Usage
1. Restart Django server after updates
2. Visit AI chat page - provider status shown in top bar
3. Check health: `curl http://localhost:8000/ai/health/`
4. AI automatically fails over if primary provider fails

## Creating Records via AI
Prompt examples:
- "Create a contact named John Doe with email john@example.com"
- "Add product: iPhone 15, SKU: IP15, price 999"
- "Create invoice for John Doe with 2x iPhone 15"

AI responds with JSON action and automatically creates records.
