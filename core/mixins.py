"""
الميكسنز المشتركة لمشروع S-ACM.
Common Mixins

يحتوي هذا الملف على ميكسنز للـ Views.
"""

import logging
from typing import List, Optional

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import JsonResponse
from django.shortcuts import redirect

logger = logging.getLogger(__name__)


class PermissionRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    ميكسن للتحقق من الصلاحيات في Class-Based Views.
    
    Usage:
        class MyView(PermissionRequiredMixin, View):
            required_permission = 'can_upload_file'
            # أو
            required_permissions = ['can_upload_file', 'can_edit_file']
    """
    
    required_permission: Optional[str] = None
    required_permissions: Optional[List[str]] = None
    
    def test_func(self) -> bool:
        """التحقق من الصلاحية."""
        user = self.request.user
        
        if user.is_superuser:
            return True
        
        # صلاحية واحدة
        if self.required_permission:
            return user.has_permission(self.required_permission)
        
        # عدة صلاحيات (أي واحدة منها)
        if self.required_permissions:
            return any(
                user.has_permission(perm) for perm in self.required_permissions
            )
        
        return True
    
    def handle_no_permission(self):
        """التعامل مع رفض الصلاحية."""
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'error': 'ليس لديك صلاحية للقيام بهذا الإجراء'
            }, status=403)
        
        messages.error(self.request, 'ليس لديك صلاحية للقيام بهذا الإجراء')
        return redirect('users:dashboard')


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    ميكسن للتحقق من الدور في Class-Based Views.
    
    Usage:
        class AdminView(RoleRequiredMixin, View):
            required_role = 'Admin'
            # أو
            required_roles = ['Admin', 'Instructor']
    """
    
    required_role: Optional[str] = None
    required_roles: Optional[List[str]] = None
    
    def test_func(self) -> bool:
        """التحقق من الدور."""
        user = self.request.user
        
        if user.is_superuser:
            return True
        
        user_role = user.get_role_name()
        
        # دور واحد
        if self.required_role:
            return user_role == self.required_role
        
        # عدة أدوار
        if self.required_roles:
            return user_role in self.required_roles
        
        return True
    
    def handle_no_permission(self):
        """التعامل مع رفض الصلاحية."""
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'error': 'ليس لديك صلاحية للقيام بهذا الإجراء'
            }, status=403)
        
        messages.error(self.request, 'ليس لديك صلاحية للقيام بهذا الإجراء')
        return redirect('users:dashboard')


class AjaxResponseMixin:
    """
    ميكسن لدعم استجابات AJAX.
    
    Usage:
        class MyView(AjaxResponseMixin, View):
            def post(self, request):
                # معالجة الطلب
                return self.json_response({'success': True})
    """
    
    def json_response(
        self,
        data: dict,
        status: int = 200
    ) -> JsonResponse:
        """
        إرجاع استجابة JSON.
        
        Args:
            data: البيانات
            status: رمز الحالة
            
        Returns:
            JsonResponse
        """
        return JsonResponse(data, status=status)
    
    def success_response(
        self,
        message: str = "تمت العملية بنجاح",
        data: dict = None
    ) -> JsonResponse:
        """
        إرجاع استجابة نجاح.
        
        Args:
            message: رسالة النجاح
            data: بيانات إضافية
            
        Returns:
            JsonResponse
        """
        response = {'success': True, 'message': message}
        if data:
            response['data'] = data
        return self.json_response(response)
    
    def error_response(
        self,
        message: str = "حدث خطأ",
        status: int = 400
    ) -> JsonResponse:
        """
        إرجاع استجابة خطأ.
        
        Args:
            message: رسالة الخطأ
            status: رمز الحالة
            
        Returns:
            JsonResponse
        """
        return self.json_response({
            'success': False,
            'error': message
        }, status=status)


class ActivityLogMixin:
    """
    ميكسن لتسجيل النشاط تلقائياً.
    
    Usage:
        class MyView(ActivityLogMixin, View):
            activity_type = 'View'
            activity_description = 'عرض الصفحة'
    """
    
    activity_type: str = 'View'
    activity_description: str = ''
    
    def dispatch(self, request, *args, **kwargs):
        """تسجيل النشاط عند كل طلب."""
        response = super().dispatch(request, *args, **kwargs)
        
        if request.user.is_authenticated:
            self._log_activity(request)
        
        return response
    
    def _log_activity(self, request):
        """تسجيل النشاط."""
        from apps.notifications.models import UserActivity
        from core.decorators import get_client_ip
        
        try:
            UserActivity.log(
                user=request.user,
                activity_type=self.activity_type,
                description=self.activity_description or f"الوصول إلى {self.__class__.__name__}",
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
        except Exception as e:
            logger.error(f"فشل تسجيل النشاط: {e}")


class PaginationMixin:
    """
    ميكسن للترقيم.
    
    Usage:
        class MyListView(PaginationMixin, ListView):
            paginate_by = 20
    """
    
    paginate_by = 20
    
    def get_paginate_by(self, queryset):
        """الحصول على عدد العناصر في الصفحة."""
        # السماح بتحديد العدد من الـ URL
        per_page = self.request.GET.get('per_page')
        if per_page and per_page.isdigit():
            return min(int(per_page), 100)  # حد أقصى 100
        return self.paginate_by
