"""
الـ Views المشتركة لمشروع S-ACM.
Common Views

يحتوي هذا الملف على صفحات الخطأ والصفحات العامة.
"""

from django.shortcuts import render


def error_404(request, exception=None):
    """صفحة الخطأ 404 - الصفحة غير موجودة."""
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    """صفحة الخطأ 500 - خطأ في الخادم."""
    return render(request, 'errors/500.html', status=500)


def error_403(request, exception=None):
    """صفحة الخطأ 403 - الوصول مرفوض."""
    return render(request, 'errors/403.html', status=403)
