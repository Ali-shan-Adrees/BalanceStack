from .models import ActivityLog

def log_activity(user, module, action, description=""):
    """
    Utility function to log an activity.
    """
    ActivityLog.objects.create(
        user=user,
        module=module,
        action=action,
        description=description
    )
