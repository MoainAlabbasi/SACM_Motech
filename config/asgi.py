"""
تكوين ASGI لمشروع S-ACM.
ASGI Configuration for S-ACM Project

يُستخدم هذا الملف لدعم WebSockets والتطبيقات غير المتزامنة مستقبلاً.
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

application = get_asgi_application()
