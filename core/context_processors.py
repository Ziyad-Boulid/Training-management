from .models import Notification


def employee_notifications(request):
    if not request.user.is_authenticated or not hasattr(request.user, "employee_profile"):
        return {"unread_notifications": [], "unread_notification_count": 0}

    notifications = Notification.objects.filter(user=request.user, is_read=False)[:5]
    return {
        "unread_notifications": notifications,
        "unread_notification_count": notifications.count(),
    }
