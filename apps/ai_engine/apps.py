"""
تكوين تطبيق محرك الذكاء الاصطناعي.
AI Engine Application Configuration
"""

from django.apps import AppConfig


class AiEngineConfig(AppConfig):
    """تكوين تطبيق محرك الذكاء الاصطناعي."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ai_engine'
    verbose_name = 'محرك الذكاء الاصطناعي'
