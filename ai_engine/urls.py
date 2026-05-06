from django.urls import path
from . import views

app_name = 'ai_engine'

urlpatterns = [
    path('chat/', views.ai_chat, name='ai_chat'),
    path('chat/<int:conversation_id>/', views.ai_chat, name='ai_chat_detail'),
    path('chat/new/', views.new_chat, name='new_chat'),
    path('insights/', views.ai_insights, name='ai_insights'),
    path('popup-chat/', views.ai_popup_chat, name='ai_popup_chat'),
    path('health/', views.ai_health_check, name='ai_health'),
    path('api/chat/', views.ai_api_chat, name='ai_api_chat'),
    path('api/health/', views.ai_api_health, name='ai_api_health'),
]
