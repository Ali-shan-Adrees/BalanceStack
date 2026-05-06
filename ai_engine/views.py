from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import AIConversation, AIMessage
from .services import get_ai_response, get_ai_service
from django.utils import timezone
from core.utils import log_activity
import json


@login_required
def ai_chat(request, conversation_id=None):
    conversations = AIConversation.objects.filter(user=request.user).order_by('-updated_at')
    
    current_conversation = None
    if conversation_id:
        current_conversation = get_object_or_404(AIConversation, id=conversation_id, user=request.user)
    elif conversations.exists():
        current_conversation = conversations.first()
    
    if request.method == "POST":
        user_prompt = request.POST.get('prompt', '').strip()
        if user_prompt:
            if not current_conversation:
                current_conversation = AIConversation.objects.create(
                    user=request.user,
                    title=user_prompt[:50] + "..." if len(user_prompt) > 50 else user_prompt
                )
            
            AIMessage.objects.create(
                conversation=current_conversation,
                role='user',
                content=user_prompt
            )
            
            msg_history = current_conversation.messages.all().order_by('created_at')
            api_messages = [
                {"role": msg.role, "content": msg.content} 
                for msg in msg_history
            ]
            
            response = get_ai_response(api_messages)
            
            if "error" in response:
                messages.error(request, f"AI Error: {response['error']}")
            else:
                if "action" in response:
                    action_data = response["action"]
                    if action_data.get("action") == "create_record":
                        created = create_erp_record(request.user, action_data)
                        if created:
                            messages.success(request, f"{action_data.get('message', created)}")
                        else:
                            messages.warning(request, "AI suggested creating a record, but it failed. Please try manually.")
                
                AIMessage.objects.create(
                    conversation=current_conversation,
                    role='assistant',
                    content=response["content"]
                )
                current_conversation.updated_at = timezone.now()
                current_conversation.save()
                
                log_activity(request.user, 'ai', "AI Chat Interaction", f"Prompt: {user_prompt[:50]}...")
            
            return redirect('ai_engine:ai_chat_detail', conversation_id=current_conversation.id)

    chat_messages = []
    if current_conversation:
        chat_messages = current_conversation.messages.all().order_by('created_at')

    context = {
        'conversations': conversations,
        'current_conversation': current_conversation,
        'chat_messages': chat_messages,
        'title': 'AI Assistant'
    }
    return render(request, 'ai_engine/chat.html', context)


@login_required
def ai_insights(request):
    from dashboard.services import get_dashboard_overview
    overview = get_dashboard_overview()
    
    from contacts.models import Contact
    from accounting.models import Invoice
    from django.db.models import Sum
    
    top_customer = Contact.objects.annotate(
        total_spent=Sum('invoices__total_amount')
    ).order_by('-total_spent').first()
    
    context = {
        'overview': overview,
        'top_customer': top_customer,
        'title': 'AI Business Insights'
    }
    return render(request, 'ai_engine/insights.html', context)


@login_required
def new_chat(request):
    AIConversation.objects.create(user=request.user, title="New Chat")
    return redirect('ai_engine:ai_chat')


@login_required
def ai_health_check(request):
    """Health check endpoint for AI providers"""
    try:
        service = get_ai_service()
        health = service.health_check()
        
        return JsonResponse({
            "status": "ok",
            "groq": health.get("groq", "not_configured"),
            "ollama": health.get("ollama", "unavailable"),
            "active": health.get("active", "none")
        })
    except Exception as e:
        return JsonResponse({
            "status": "error",
            "message": str(e)
        }, status=500)


@csrf_exempt
@login_required
def ai_api_chat(request):
    """
    POST /api/ai/chat/
    Request: {"message": "Hello"}
    Response: {"provider": "groq", "response": "Hello! How can I help?"}
    """
    if request.method != "POST":
        return JsonResponse({"status": "error", "message": "Only POST allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return JsonResponse({"status": "error", "message": "Empty message"})
        
        messages_list = [{"role": "user", "content": user_message}]
        
        response = get_ai_response(messages_list)
        
        if "error" in response:
            return JsonResponse({
                "status": "error",
                "provider": response.get("provider", "none"),
                "response": response["error"]
            }, status=503)
        
        return JsonResponse({
            "status": "success",
            "provider": response["provider"],
            "response": response["content"]
        })
        
    except json.JSONDecodeError:
        return JsonResponse({"status": "error", "message": "Invalid JSON"}, status=400)
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)


@csrf_exempt
def ai_api_health(request):
    """
    GET /api/ai/health/
    Response: {"groq": "available/unavailable", "ollama": "available/unavailable", "active": "groq"}
    """
    try:
        service = get_ai_service()
        health = service.health_check()
        
        return JsonResponse({
            "groq": health.get("groq", "not_configured"),
            "ollama": health.get("ollama", "unavailable"),
            "active": health.get("active", "none")
        })
    except Exception as e:
        return JsonResponse({
            "status": "error",
            "message": str(e)
        }, status=500)


@login_required
def ai_popup_chat(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_prompt = data.get('prompt', '').strip()
            conversation_id = data.get('conversation_id')
            
            if not user_prompt:
                return JsonResponse({"status": "error", "message": "Empty prompt"})
            
            current_conversation = None
            if conversation_id:
                current_conversation = AIConversation.objects.filter(id=conversation_id, user=request.user).first()
            
            if not current_conversation:
                current_conversation = AIConversation.objects.create(
                    user=request.user,
                    title=user_prompt[:50] + "..." if len(user_prompt) > 50 else user_prompt
                )
            
            AIMessage.objects.create(
                conversation=current_conversation,
                role='user',
                content=user_prompt
            )
            
            msg_history = current_conversation.messages.all().order_by('created_at')
            api_messages = [{"role": m.role, "content": m.content} for m in msg_history]
            
            response = get_ai_response(api_messages)
            
            if "error" in response:
                return JsonResponse({
                    "status": "error", 
                    "message": response["error"],
                    "provider": response.get("provider", "none")
                })
            
            assistant_msg = AIMessage.objects.create(
                conversation=current_conversation,
                role='assistant',
                content=response["content"]
            )
            current_conversation.updated_at = timezone.now()
            current_conversation.save()
            
            record_created = None
            if "action" in response:
                action_data = response["action"]
                if action_data.get("action") == "create_record":
                    record_created = create_erp_record(request.user, action_data)
                    if record_created:
                        log_activity(request.user, 'ai', "AI Created Record", f"Created: {record_created}")
            
            log_activity(request.user, 'ai', "AI Popup Interaction", f"Prompt: {user_prompt[:50]}...")
            
            return JsonResponse({
                "status": "success",
                "content": assistant_msg.content,
                "conversation_id": current_conversation.id,
                "record_created": record_created,
                "provider": response.get("provider", "unknown")
            })
        except json.JSONDecodeError:
            return JsonResponse({"status": "error", "message": "Invalid JSON in request"})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})
    return JsonResponse({"status": "error", "message": "Invalid request method"})


def create_erp_record(user, action_data):
    """Create ERP records based on AI action data"""
    try:
        model_type = action_data.get("model")
        data = action_data.get("data", {})
        
        if model_type == "contact":
            from contacts.models import Contact
            contact = Contact.objects.create(
                user=user,
                full_name=data.get("full_name", ""),
                email=data.get("email", ""),
                phone=data.get("phone", ""),
                company=data.get("company", ""),
                is_active=True
            )
            return f"Contact: {contact.full_name}"
        
        elif model_type == "product":
            from products.models import Product
            product = Product.objects.create(
                user=user,
                name=data.get("name", ""),
                description=data.get("description", ""),
                sku=data.get("sku", ""),
                price=data.get("price", 0),
                cost_price=data.get("cost_price", 0),
                quantity=data.get("quantity", 0)
            )
            return f"Product: {product.name}"
        
        elif model_type == "invoice":
            from contacts.models import Contact
            from accounting.models import Invoice, InvoiceLine
            from products.models import Product
            
            contact_email = data.get("customer_email", "")
            contact = Contact.objects.filter(email=contact_email, user=user).first()
            if not contact:
                contact = Contact.objects.create(
                    user=user,
                    full_name=data.get("customer_name", ""),
                    email=contact_email,
                    is_active=True
                )
            
            invoice = Invoice.objects.create(
                user=user,
                customer=contact,
                status='draft'
            )
            
            items = data.get("items", [])
            for item in items:
                product = Product.objects.filter(name=item.get("product_name"), user=user).first()
                if product:
                    InvoiceLine.objects.create(
                        invoice=invoice,
                        product=product,
                        quantity=item.get("quantity", 1),
                        unit_price=product.price
                    )
            
            return f"Invoice #{invoice.id} for {contact.full_name}"
        
        return None
    except Exception as e:
        return f"Error: {str(e)}"
