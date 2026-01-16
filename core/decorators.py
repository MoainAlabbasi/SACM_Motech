"""
الديكوريتورز المشتركة لمشروع S-ACM.
Common Decorators

يحتوي هذا الملف على ديكوريتورز للتحقق من الصلاحيات والمصادقة.
"""

import functools
import logging
from typing import Callable, List, Optional, Union

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

logger = logging.getLogger(__name__)


def require_permission(permission_name: Union[str, List[str]]):
    """
    ديكوريتور للتحقق من امتلاك المستخدم لصلاحية معينة.
    
    Args:
        permission_name: اسم الصلاحية أو قائمة بأسماء الصلاحيات
        
    Usage:
        @require_permission('can_upload_file')
        def upload_view(request):
            ...
        
        @require_permission(['can_edit_file', 'can_delete_file'])
        def manage_file_view(request):
            ...
    """
    def decorator(view_func: Callable) -> Callable:
        @functools.wraps(view_func)
        @login_required
        def wrapper(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            user = request.user
            
            # تحويل إلى قائمة إذا كان نصاً
            permissions = [permission_name] if isinstance(permission_name, str) else permission_name
            
            # التحقق من الصلاحيات
            has_permission = any(user.has_permission(perm) for perm in permissions)
            
            if not has_permission:
                logger.warning(
                    f"رفض وصول: {user.academic_id} حاول الوصول إلى {view_func.__name__} "
                    f"بدون صلاحية {permissions}"
                )
                
                # التعامل مع طلبات AJAX
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'error': 'ليس لديك صلاحية للقيام بهذا الإجراء'
                    }, status=403)
                
                messages.error(request, 'ليس لديك صلاحية للقيام بهذا الإجراء')
                return redirect('users:dashboard')
            
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator


def require_role(role_names: Union[str, List[str]]):
    """
    ديكوريتور للتحقق من دور المستخدم.
    
    Args:
        role_names: اسم الدور أو قائمة بأسماء الأدوار
        
    Usage:
        @require_role('Admin')
        def admin_view(request):
            ...
        
        @require_role(['Admin', 'Instructor'])
        def staff_view(request):
            ...
    """
    def decorator(view_func: Callable) -> Callable:
        @functools.wraps(view_func)
        @login_required
        def wrapper(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            user = request.user
            
            # تحويل إلى قائمة إذا كان نصاً
            roles = [role_names] if isinstance(role_names, str) else role_names
            
            # التحقق من الدور
            user_role = user.get_role_name()
            has_role = user_role in roles or user.is_superuser
            
            if not has_role:
                logger.warning(
                    f"رفض وصول: {user.academic_id} (دور: {user_role}) "
                    f"حاول الوصول إلى {view_func.__name__}"
                )
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'error': 'ليس لديك صلاحية للقيام بهذا الإجراء'
                    }, status=403)
                
                messages.error(request, 'ليس لديك صلاحية للقيام بهذا الإجراء')
                return redirect('users:dashboard')
            
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator


def ajax_required(view_func: Callable) -> Callable:
    """
    ديكوريتور للتأكد من أن الطلب AJAX.
    
    Usage:
        @ajax_required
        def api_view(request):
            ...
    """
    @functools.wraps(view_func)
    def wrapper(request: HttpRequest, *args, **kwargs) -> HttpResponse:
        if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'error': 'هذا الطلب يتطلب AJAX'
            }, status=400)
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


def log_activity(activity_type: str, description: str = ""):
    """
    ديكوريتور لتسجيل نشاط المستخدم تلقائياً.
    
    Args:
        activity_type: نوع النشاط
        description: وصف النشاط
        
    Usage:
        @log_activity('View', 'عرض لوحة التحكم')
        def dashboard_view(request):
            ...
    """
    def decorator(view_func: Callable) -> Callable:
        @functools.wraps(view_func)
        @login_required
        def wrapper(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            from apps.notifications.models import UserActivity
            
            # تنفيذ الـ View
            response = view_func(request, *args, **kwargs)
            
            # تسجيل النشاط
            try:
                UserActivity.log(
                    user=request.user,
                    activity_type=activity_type,
                    description=description or f"الوصول إلى {view_func.__name__}",
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            except Exception as e:
                logger.error(f"فشل تسجيل النشاط: {e}")
            
            return response
        
        return wrapper
    return decorator


def rate_limit(max_requests: int, period_seconds: int = 3600):
    """
    ديكوريتور لتحديد معدل الطلبات.
    
    Args:
        max_requests: الحد الأقصى للطلبات
        period_seconds: الفترة الزمنية بالثواني
        
    Usage:
        @rate_limit(10, 3600)  # 10 طلبات في الساعة
        def ai_summary_view(request):
            ...
    """
    def decorator(view_func: Callable) -> Callable:
        @functools.wraps(view_func)
        @login_required
        def wrapper(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            from django.core.cache import cache
            
            user = request.user
            cache_key = f"rate_limit:{view_func.__name__}:{user.id}"
            
            # الحصول على عدد الطلبات الحالي
            current_count = cache.get(cache_key, 0)
            
            if current_count >= max_requests:
                logger.warning(
                    f"تجاوز حد الطلبات: {user.academic_id} في {view_func.__name__}"
                )
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'error': f'تجاوزت الحد المسموح ({max_requests} طلب). حاول لاحقاً.'
                    }, status=429)
                
                messages.error(
                    request,
                    f'تجاوزت الحد المسموح ({max_requests} طلب). حاول لاحقاً.'
                )
                return redirect('users:dashboard')
            
            # تنفيذ الـ View
            response = view_func(request, *args, **kwargs)
            
            # تحديث العداد
            cache.set(cache_key, current_count + 1, period_seconds)
            
            return response
        
        return wrapper
    return decorator


def get_client_ip(request: HttpRequest) -> Optional[str]:
    """
    الحصول على عنوان IP للعميل.
    
    Args:
        request: كائن الطلب
        
    Returns:
        عنوان IP أو None
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
