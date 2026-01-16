"""
تكوين لوحة تحكم Django Admin لتطبيق الذكاء الاصطناعي.
AI Engine Admin Configuration
"""

from django.contrib import admin

from .models import AICache


@admin.register(AICache)
class AICacheAdmin(admin.ModelAdmin):
    """إدارة كاش الذكاء الاصطناعي."""
    
    list_display = [
        'file', 'request_type', 'is_valid', 'hit_count',
        'response_time', 'created_at', 'expires_at'
    ]
    list_filter = ['request_type', 'created_at']
    search_fields = ['file__title', 'request_params']
    ordering = ['-created_at']
    
    fieldsets = (
        ('الملف والطلب', {
            'fields': ('file', 'request_type', 'request_params')
        }),
        ('الاستجابة', {
            'fields': ('response_content', 'response_time')
        }),
        ('الإحصائيات', {
            'fields': ('hit_count', 'is_valid')
        }),
        ('التواريخ', {
            'fields': ('created_at', 'expires_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'hit_count', 'response_time']
    autocomplete_fields = ['file']
    
    actions = ['invalidate_cache', 'clear_expired']
    
    def invalidate_cache(self, request, queryset):
        """إبطال الكاش المحدد."""
        updated = queryset.update(is_valid=False)
        self.message_user(request, f'تم إبطال {updated} سجل كاش')
    invalidate_cache.short_description = 'إبطال الكاش المحدد'
    
    def clear_expired(self, request, queryset):
        """حذف الكاش المنتهي الصلاحية."""
        from django.utils import timezone
        deleted, _ = AICache.objects.filter(expires_at__lt=timezone.now()).delete()
        self.message_user(request, f'تم حذف {deleted} سجل كاش منتهي الصلاحية')
    clear_expired.short_description = 'حذف الكاش المنتهي'
