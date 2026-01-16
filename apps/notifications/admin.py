"""
تكوين لوحة تحكم Django Admin لتطبيق الإشعارات.
Notifications Admin Configuration
"""

from django.contrib import admin

from .models import Notification, NotificationRecipient, UserActivity


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """إدارة الإشعارات."""
    
    list_display = [
        'title', 'sender', 'notification_type', 'priority',
        'is_active', 'recipients_count', 'created_at'
    ]
    list_filter = ['notification_type', 'priority', 'is_active', 'created_at']
    search_fields = ['title', 'body', 'sender__full_name']
    ordering = ['-created_at']
    
    fieldsets = (
        ('محتوى الإشعار', {
            'fields': ('title', 'body', 'notification_type', 'priority')
        }),
        ('المرسل والروابط', {
            'fields': ('sender', 'related_course', 'related_file', 'action_url')
        }),
        ('الإعدادات', {
            'fields': ('is_active', 'expires_at')
        }),
        ('التواريخ', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at']
    autocomplete_fields = ['sender', 'related_course', 'related_file']
    
    def recipients_count(self, obj):
        """عدد المستلمين."""
        return obj.recipients.count()
    recipients_count.short_description = 'عدد المستلمين'


@admin.register(NotificationRecipient)
class NotificationRecipientAdmin(admin.ModelAdmin):
    """إدارة مستلمي الإشعارات."""
    
    list_display = ['notification', 'user', 'major', 'level', 'is_read', 'read_at']
    list_filter = ['is_read', 'major', 'level']
    search_fields = ['notification__title', 'user__full_name']
    ordering = ['-notification__created_at']
    
    autocomplete_fields = ['notification', 'user', 'major', 'level']


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    """إدارة سجل النشاط."""
    
    list_display = ['user', 'activity_type', 'file', 'ip_address', 'activity_time']
    list_filter = ['activity_type', 'activity_time']
    search_fields = ['user__full_name', 'user__academic_id', 'description', 'ip_address']
    ordering = ['-activity_time']
    
    readonly_fields = ['user', 'activity_type', 'file', 'description', 'ip_address', 'user_agent', 'extra_data', 'activity_time']
    
    def has_add_permission(self, request):
        """منع إضافة سجلات يدوياً."""
        return False
    
    def has_change_permission(self, request, obj=None):
        """منع التعديل."""
        return False
