"""
تكوين WSGI لمشروع S-ACM.
WSGI Configuration for S-ACM Project

يُستخدم هذا الملف لتشغيل التطبيق على خوادم WSGI مثل Gunicorn.
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

application = get_wsgi_application()
