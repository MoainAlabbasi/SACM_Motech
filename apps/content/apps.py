"""
تكوين تطبيق المحتوى.
Content Application Configuration
"""

from django.apps import AppConfig


class ContentConfig(AppConfig):
    """تكوين تطبيق إدارة المحتوى التعليمي."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.content'
    verbose_name = 'إدارة المحتوى'
