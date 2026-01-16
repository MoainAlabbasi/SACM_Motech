"""
تكوين URL الرئيسي لمشروع S-ACM.
Main URL Configuration for S-ACM Project
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # لوحة تحكم Django
    path('admin/', admin.site.urls),
    
    # تطبيقات المشروع
    path('', include('apps.users.urls', namespace='users')),
    path('courses/', include('apps.courses.urls', namespace='courses')),
    path('content/', include('apps.content.urls', namespace='content')),
    path('notifications/', include('apps.notifications.urls', namespace='notifications')),
    path('ai/', include('apps.ai_engine.urls', namespace='ai_engine')),
]

# إضافة مسارات الملفات الثابتة والوسائط في بيئة التطوير
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    # Debug Toolbar
    try:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass

# تخصيص عناوين صفحات الخطأ
handler404 = 'core.views.error_404'
handler500 = 'core.views.error_500'
handler403 = 'core.views.error_403'
