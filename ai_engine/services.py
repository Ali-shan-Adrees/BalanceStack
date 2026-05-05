"""
AI Engine Services - Simplified interface using provider architecture
"""
import re
import json
import logging
from django.conf import settings
from .providers import get_provider_manager, AIProviderError

logger = logging.getLogger(__name__)


def get_erp_context():
    """Fetches real-time ERP metrics to provide context to the AI."""
    try:
        from dashboard.services import get_dashboard_overview
        overview = get_dashboard_overview()
        counts = overview.get('counts', {})
        kpis = overview.get('kpis', {})
        
        context = f"""
CURRENT ERP DATA SUMMARY:
- Total Customers: {counts.get('customers', 0)}
- Total Products: {counts.get('products', 0)}
- Total Revenue: ${counts.get('revenue', 0):,.2f}
- Pending Invoices: {counts.get('pending_invoices', 0)}
- Low Stock Items: {counts.get('low_stock', 0)}
- Collection Rate: {kpis.get('collection_rate', 0)}%
- Total Receivables: ${kpis.get('total_receivables', 0):,.2f}
- Overdue Invoices: {kpis.get('overdue_invoices', 0)}
"""
        return context
    except Exception as e:
        logger.error(f"Failed to fetch ERP context: {e}")
        return "Unable to fetch real-time ERP data at the moment."


def get_system_prompt():
    """Returns the system prompt with ERP context"""
    bot_name = getattr(settings, 'NEBULA_BOT_NAME', 'Nebula')
    erp_context = get_erp_context()
    
    return f"""You are {bot_name}, an AI assistant for BalanceStack ERP system.

Current ERP Data: {erp_context}

RESPONSE RULES:
1. If user asks to CREATE a record (contact, product, invoice), respond with ONLY a JSON object:
{{"action": "create_record", "model": "contact", "data": {{"full_name": "Name", "email": "email@test.com"}}, "message": "Contact created successfully."}}

2. For PRODUCTS use: "model": "product" with data: {{"name": "Item", "description": "Desc", "sku": "SKU1", "price": 100, "cost_price": 80, "quantity": 10}}

3. For INVOICES use: "model": "invoice" with data: {{"customer_name": "John", "customer_email": "john@test.com", "items": [{{"product_name": "Item", "quantity": 2}}]}}

4. If NO creation needed, respond with helpful text (NOT JSON).
5. Be concise, professional, and accurate."""


def get_ai_response(messages):
    """
    Get AI response with automatic provider failover.
    Returns: {"content": str, "action": dict (optional), "provider": str}
    """
    try:
        manager = get_provider_manager()
        system_prompt = get_system_prompt()
        
        logger.info(f"AI request with {len(messages)} messages")
        
        # Call API with failover
        content, provider_name = manager.call_with_failover(messages, system_prompt)
        
        logger.info(f"AI response from {provider_name}: {len(content)} chars")
        
        # Try to parse JSON action from response
        result = {"content": content, "provider": provider_name}
        
        try:
            # Look for JSON in response
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                parsed = json.loads(json_match.group())
                if parsed.get('action') == 'create_record':
                    result['action'] = parsed
                    logger.info(f"Detected create_record action: {parsed.get('model')}")
        except json.JSONDecodeError as e:
            logger.debug(f"JSON parse failed (not an error): {e}")
        
        return result
        
    except AIProviderError as e:
        logger.error(f"AI Provider error: {e}")
        return {"error": str(e), "provider": "none"}
    except Exception as e:
        logger.error(f"Unexpected AI error: {e}")
        return {"error": "AI service temporarily unavailable", "provider": "none"}


# Backward compatibility
class GrokService:
    """Backward compatible GrokService"""
    @staticmethod
    def get_erp_context():
        return get_erp_context()
    
    @staticmethod
    def get_ai_response(messages):
        result = get_ai_response(messages)
        return result


class DeepSeekService:
    """Backward compatible DeepSeekService"""
    @staticmethod
    def get_erp_context():
        return get_erp_context()
    
    @staticmethod
    def get_ai_response(messages):
        result = get_ai_response(messages)
        return result
