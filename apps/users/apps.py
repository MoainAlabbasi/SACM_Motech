"""
تكوين تطبيق المستخدمين.
Users Application Configuration
"""

from django.apps import AppConfig


class UsersConfig(AppConfig):
    """تكوين تطبيق إدارة المستخدمين والصلاحيات."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.users'
    verbose_name = 'إدارة المستخدمين'
    
    def ready(self):
        """تنفيذ عند تحميل التطبيق."""
        # استيراد الإشارات (Signals) إن وجدت
        try:
            import apps.users.signals  # noqa: F401
        except ImportError:
            pass
