from django.contrib import admin
from .models import ActivityLog

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('module', 'action', 'user', 'timestamp')
    list_filter = ('module', 'user', 'timestamp')
    search_fields = ('action', 'description', 'user__username')
    readonly_fields = ('timestamp',)
