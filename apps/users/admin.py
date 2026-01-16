"""
تكوين لوحة تحكم Django Admin لتطبيق المستخدمين.
Users Admin Configuration
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html

from .models import (
    User, Role, Permission, RolePermission,
    Major, Level, VerificationCode, PasswordResetToken
)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """إدارة الأدوار."""
    
    list_display = ['role_name', 'description', 'is_active', 'permissions_count', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['role_name', 'description']
    ordering = ['role_name']
    
    def permissions_count(self, obj):
        """عدد الصلاحيات."""
        return obj.role_permissions.count()
    permissions_count.short_description = 'عدد الصلاحيات'


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    """إدارة الصلاحيات."""
    
    list_display = ['permission_name', 'category', 'description']
    list_filter = ['category']
    search_fields = ['permission_name', 'description']
    ordering = ['category', 'permission_name']


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    """إدارة ربط الأدوار بالصلاحيات."""
    
    list_display = ['role', 'permission', 'granted_at']
    list_filter = ['role', 'permission__category']
    search_fields = ['role__role_name', 'permission__permission_name']
    autocomplete_fields = ['role', 'permission']


@admin.register(Major)
class MajorAdmin(admin.ModelAdmin):
    """إدارة التخصصات."""
    
    list_display = ['major_name', 'major_code', 'is_active', 'students_count', 'courses_count']
    list_filter = ['is_active']
    search_fields = ['major_name', 'major_code']
    ordering = ['major_name']
    
    def students_count(self, obj):
        """عدد الطلاب."""
        return obj.users.filter(is_deleted=False).count()
    students_count.short_description = 'عدد الطلاب'
    
    def courses_count(self, obj):
        """عدد المقررات."""
        return obj.courses.filter(is_active=True).count()
    courses_count.short_description = 'عدد المقررات'


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    """إدارة المستويات."""
    
    list_display = ['level_name', 'level_number', 'is_active', 'students_count']
    list_filter = ['is_active']
    search_fields = ['level_name']
    ordering = ['level_number']
    
    def students_count(self, obj):
        """عدد الطلاب."""
        return obj.users.filter(is_deleted=False).count()
    students_count.short_description = 'عدد الطلاب'


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """إدارة المستخدمين."""
    
    list_display = [
        'academic_id', 'full_name', 'email', 'role',
        'account_status', 'is_active', 'last_login'
    ]
    list_filter = ['role', 'account_status', 'is_active', 'is_deleted', 'major', 'level']
    search_fields = ['academic_id', 'full_name', 'email']
    ordering = ['-created_at']
    
    fieldsets = (
        ('معلومات الحساب', {
            'fields': ('academic_id', 'email', 'password')
        }),
        ('المعلومات الشخصية', {
            'fields': ('full_name', 'profile_image')
        }),
        ('الدور والتخصص', {
            'fields': ('role', 'major', 'level')
        }),
        ('الحالة', {
            'fields': ('account_status', 'is_active', 'is_staff', 'is_superuser', 'is_deleted')
        }),
        ('الصلاحيات', {
            'fields': ('groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        ('التواريخ', {
            'fields': ('last_login', 'last_login_ip', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    add_fieldsets = (
        ('معلومات الحساب', {
            'classes': ('wide',),
            'fields': ('academic_id', 'email', 'full_name', 'password1', 'password2')
        }),
        ('الدور والتخصص', {
            'fields': ('role', 'major', 'level')
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'last_login', 'last_login_ip']
    filter_horizontal = ['groups', 'user_permissions']
    autocomplete_fields = ['role', 'major', 'level']


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    """إدارة رموز التحقق."""
    
    list_display = ['user', 'code_type', 'verification_code', 'is_used', 'expires_at', 'created_at']
    list_filter = ['code_type', 'is_used']
    search_fields = ['user__academic_id', 'user__email']
    readonly_fields = ['created_at']
    ordering = ['-created_at']


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    """إدارة رموز إعادة تعيين كلمة المرور."""
    
    list_display = ['user', 'is_used', 'expires_at', 'created_at']
    list_filter = ['is_used']
    search_fields = ['user__academic_id', 'user__email']
    readonly_fields = ['reset_token', 'created_at']
    ordering = ['-created_at']


# تخصيص عنوان لوحة التحكم
admin.site.site_header = 'نظام S-ACM - لوحة التحكم'
admin.site.site_title = 'S-ACM Admin'
admin.site.index_title = 'إدارة نظام المحتوى الأكاديمي الذكي'
