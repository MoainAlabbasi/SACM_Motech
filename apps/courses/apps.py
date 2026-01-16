"""
تكوين تطبيق المقررات.
Courses Application Configuration
"""

from django.apps import AppConfig


class CoursesConfig(AppConfig):
    """تكوين تطبيق إدارة المقررات الدراسية."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.courses'
    verbose_name = 'إدارة المقررات'
