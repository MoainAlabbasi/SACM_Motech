"""
تكوين لوحة تحكم Django Admin لتطبيق المحتوى.
Content Admin Configuration
"""

from django.contrib import admin
from django.utils.html import format_html

from .models import LectureFile


@admin.register(LectureFile)
class LectureFileAdmin(admin.ModelAdmin):
    """إدارة الملفات."""
    
    list_display = [
        'title', 'course', 'uploader', 'file_type',
        'is_visible', 'is_active', 'download_count', 'upload_date'
    ]
    list_filter = ['file_type', 'is_visible', 'is_active', 'course__major', 'upload_date']
    search_fields = ['title', 'description', 'course__course_name', 'uploader__full_name']
    ordering = ['-upload_date']
    
    fieldsets = (
        ('معلومات الملف', {
            'fields': ('title', 'description', 'file', 'file_type')
        }),
        ('المقرر والمرفع', {
            'fields': ('course', 'uploader')
        }),
        ('الإعدادات', {
            'fields': ('is_visible', 'is_active')
        }),
        ('الإحصائيات', {
            'fields': ('download_count', 'view_count', 'file_size'),
            'classes': ('collapse',)
        }),
        ('التواريخ', {
            'fields': ('upload_date', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['download_count', 'view_count', 'file_size', 'upload_date', 'updated_at']
    autocomplete_fields = ['course', 'uploader']
    
    actions = ['make_visible', 'make_hidden', 'soft_delete']
    
    def make_visible(self, request, queryset):
        """جعل الملفات مرئية."""
        updated = queryset.update(is_visible=True)
        self.message_user(request, f'تم جعل {updated} ملف مرئياً')
    make_visible.short_description = 'جعل الملفات مرئية'
    
    def make_hidden(self, request, queryset):
        """إخفاء الملفات."""
        updated = queryset.update(is_visible=False)
        self.message_user(request, f'تم إخفاء {updated} ملف')
    make_hidden.short_description = 'إخفاء الملفات'
    
    def soft_delete(self, request, queryset):
        """حذف ناعم للملفات."""
        for file in queryset:
            file.soft_delete()
        self.message_user(request, f'تم حذف {queryset.count()} ملف')
    soft_delete.short_description = 'حذف الملفات (ناعم)'
