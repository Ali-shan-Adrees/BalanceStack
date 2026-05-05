from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import AIConversation, AIMessage
from .services import GrokService
from django.utils import timezone
from core.utils import log_activity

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
            # If no conversation exists, create one
            if not current_conversation:
                current_conversation = AIConversation.objects.create(
                    user=request.user,
                    title=user_prompt[:50] + "..." if len(user_prompt) > 50 else user_prompt
                )
            
            # Save user message
            AIMessage.objects.create(
                conversation=current_conversation,
                role='user',
                content=user_prompt
            )
            
            # Prepare messages for API (last 10 messages for context)
            msg_history = current_conversation.messages.all().order_by('created_at')
            api_messages = [
                {"role": msg.role, "content": msg.content} 
                for msg in msg_history
            ]
            
            # Get AI response
            response = GrokService.get_ai_response(api_messages)
            
            if "error" in response:
                messages.error(request, response["error"])
            else:
                # Save assistant message
                AIMessage.objects.create(
                    conversation=current_conversation,
                    role='assistant',
                    content=response["content"]
                )
                # Update conversation timestamp
                current_conversation.updated_at = timezone.now()
                current_conversation.save()
                
                # Log Activity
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
    
    # Simple logic to find top customer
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
    # Just redirect to chat without a conversation ID to trigger creation on first message
    # Or explicitly create one
    AIConversation.objects.create(user=request.user, title="New Chat")
    return redirect('ai_engine:ai_chat')

from django.http import JsonResponse
import json

@login_required
def ai_popup_chat(request):
    if request.method == "POST":
        data = json.loads(request.body)
        user_prompt = data.get('prompt', '').strip()
        conversation_id = data.get('conversation_id')
        
        current_conversation = None
        if conversation_id:
            current_conversation = AIConversation.objects.filter(id=conversation_id, user=request.user).first()
        
        if not current_conversation:
            current_conversation = AIConversation.objects.create(
                user=request.user,
                title=user_prompt[:50] + "..." if len(user_prompt) > 50 else user_prompt
            )
        
        # Save user message
        AIMessage.objects.create(
            conversation=current_conversation,
            role='user',
            content=user_prompt
        )
        
        # Prepare messages
        msg_history = current_conversation.messages.all().order_by('created_at')
        api_messages = [{"role": m.role, "content": m.content} for m in msg_history]
        
        # Get response
        response = GrokService.get_ai_response(api_messages)
        
        if "error" in response:
            return JsonResponse({"status": "error", "message": response["error"]})
        
        # Save assistant message
        assistant_msg = AIMessage.objects.create(
            conversation=current_conversation,
            role='assistant',
            content=response["content"]
        )
        current_conversation.updated_at = timezone.now()
        current_conversation.save()
        
        # Log Activity
        log_activity(request.user, 'ai', "AI Popup Interaction", f"Prompt: {user_prompt[:50]}...")
        
        return JsonResponse({
            "status": "success",
            "content": assistant_msg.content,
            "conversation_id": current_conversation.id
        })
    return JsonResponse({"status": "error", "message": "Invalid request"})
