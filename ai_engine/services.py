import requests
import json
from django.conf import settings
from dashboard.services import get_dashboard_overview
import re

class DeepSeekService:
    API_URL = "https://api.deepseek.com/chat/completions"
    
    @staticmethod
    def get_erp_context():
        """Fetches real-time ERP metrics to provide context to the AI."""
        try:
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
            return "Unable to fetch real-time ERP data at the moment."
    
    @staticmethod
    def get_ai_response(messages):
        """Sends messages to DeepSeek API and returns the response content."""
        api_key = getattr(settings, 'DEEPSEEK_API_KEY', None)
        if not api_key:
            return {"error": "DEEPSEEK_API_KEY not configured."}
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        
        erp_context = DeepSeekService.get_erp_context()
        
        system_prompt = {
            "role": "system",
            "content": f"""You are {settings.NEBULA_BOT_NAME}, a professional AI business assistant integrated into the BalanceStack ERP system. 
            Your goal is to help users manage their business, analyze data, and perform ERP operations.
            
            Here is the current state of the ERP: {erp_context}
            
            When user asks you to create any record (contact, product, invoice, stock), you MUST respond with a JSON object in this exact format:
            {{
                "action": "create_record",
                "model": "contact",
                "data": {{
                    "full_name": "John Doe",
                    "email": "john@example.com",
                    "phone": "1234567890",
                    "company": "ABC Corp"
                }},
                "message": "Contact John Doe has been created successfully."
            }}
            
            For products use model "product" with: name, description, sku, price, cost_price, quantity
            For invoices use model "invoice" with: customer_name, customer_email, items: [{{"product_name": "Product", "quantity": 1}}]
            
            If no action is needed, just respond with helpful text (no JSON).
            Be concise, professional, and helpful."""
        }
        
        data = {
            "model": "deepseek-chat",
            "messages": [system_prompt] + messages,
            "stream": False
        }
        
        try:
            response = requests.post(DeepSeekService.API_URL, headers=headers, json=data, timeout=30)
            
            if response.status_code != 200:
                return {"error": f"API Error {response.status_code}: {response.text}"}
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            # Try to parse if it contains JSON action
            try:
                json_match = re.search(r'\{[\s\S]*\}', content)
                if json_match:
                    parsed = json.loads(json_match.group())
                    if parsed.get('action') == 'create_record':
                        return {"content": content, "action": parsed}
            except Exception as e:
                pass
            
            return {"content": content}
        except requests.exceptions.RequestException as e:
            return {"error": f"API Request failed: {str(e)}"}
        except Exception as e:
            return {"error": f"An unexpected error occurred: {str(e)}"}

class GrokService:
    API_URL = "https://api.x.ai/v1/chat/completions"
    
    @staticmethod
    def get_erp_context():
        """Fetches real-time ERP metrics to provide context to the AI."""
        try:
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
            return "Unable to fetch real-time ERP data at the moment."

    @staticmethod
    def get_ai_response(messages):
        """
        Sends messages to Grok API and returns the response content.
        """
        api_key = getattr(settings, 'GROK_API_KEY', None)
        if not api_key:
            return {"error": "GROK_API_KEY not configured."}
        
        api_key = api_key.strip()

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        # Fetch ERP context
        erp_context = GrokService.get_erp_context()

        # System prompt to set the persona and context
        system_prompt = {
            "role": "system",
            "content": f"""You are {settings.NEBULA_BOT_NAME}, a professional AI business assistant integrated into the BalanceStack ERP system. 
            Your goal is to help users manage their business, analyze data, and perform ERP operations.
            
            Here is the current state of the ERP: {erp_context}
            
            When user asks you to create any record (contact, product, invoice, stock), you MUST respond with a JSON object in this exact format:
            {{
                "action": "create_record",
                "model": "contact",
                "data": {{
                    "full_name": "John Doe",
                    "email": "john@example.com",
                    "phone": "1234567890",
                    "company": "ABC Corp"
                }},
                "message": "Contact John Doe has been created successfully."
            }}
            
            For products use model "product" with: name, description, sku, price, cost_price, quantity
            For invoices use model "invoice" with: customer_name, customer_email, items: [{{"product_name": "Product", "quantity": 1}}]
            
            If no action is needed, just respond with helpful text (no JSON).
            Be concise, professional, and helpful."""
        }

        data = {
            "model": getattr(settings, 'NEBULA_MODEL', 'grok-2'),
            "messages": [system_prompt] + messages,
            "stream": False
        }

        try:
            response = requests.post(GrokService.API_URL, headers=headers, json=data, timeout=30)
            
            if response.status_code != 200:
                error_body = response.text
                # Handle cases where 400/403 is returned due to lack of credits
                if any(word in error_body.lower() for word in ["credits", "license", "model not found"]):
                    return {"error": "Nebula is sleeping. This usually means your xAI account has no credits or the model is unavailable for your tier. Please check https://console.x.ai/"}
                return {"error": f"API Error {response.status_code}: {error_body}"}
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            # Try to parse if it contains JSON action
            try:
                json_match = re.search(r'\{[\s\S]*\}', content)
                if json_match:
                    parsed = json.loads(json_match.group())
                    if parsed.get('action') == 'create_record':
                        return {"content": content, "action": parsed}
            except Exception as e:
                pass
            
            return {"content": content}
        except requests.exceptions.RequestException as e:
            return {"error": f"API Request failed: {str(e)}"}
        except (KeyError, IndexError):
            return {"error": "Unexpected response format from API."}
        except Exception as e:
            return {"error": f"An unexpected error occurred: {str(e)}"}
