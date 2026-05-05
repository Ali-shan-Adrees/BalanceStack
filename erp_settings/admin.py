from django.contrib import admin
from .models import UserProfile, UserPreference

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'company_name')
    search_fields = ('user__username', 'full_name', 'company_name')

@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'theme', 'language')
    list_filter = ('theme', 'language')
