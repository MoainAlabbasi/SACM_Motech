"""
تكوين تطبيق الإشعارات.
Notifications Application Configuration
"""

from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    """تكوين تطبيق نظام الإشعارات."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.notifications'
    verbose_name = 'إدارة الإشعارات'
