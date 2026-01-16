"""
تكوين لوحة تحكم Django Admin لتطبيق المقررات.
Courses Admin Configuration
"""

from django.contrib import admin

from .models import Course, InstructorCourse


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """إدارة المقررات."""
    
    list_display = [
        'course_code', 'course_name', 'major', 'level',
        'is_active', 'files_count', 'instructors_count', 'created_at'
    ]
    list_filter = ['is_active', 'major', 'level', 'created_at']
    search_fields = ['course_code', 'course_name', 'description']
    ordering = ['major', 'level', 'course_name']
    
    fieldsets = (
        ('معلومات المقرر', {
            'fields': ('course_code', 'course_name', 'description')
        }),
        ('التخصص والمستوى', {
            'fields': ('major', 'level')
        }),
        ('الحالة', {
            'fields': ('is_active',)
        }),
        ('التواريخ', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['major', 'level']
    
    def files_count(self, obj):
        """عدد الملفات."""
        return obj.files.filter(is_active=True).count()
    files_count.short_description = 'عدد الملفات'
    
    def instructors_count(self, obj):
        """عدد المدرسين."""
        return obj.instructor_courses.filter(is_active=True).count()
    instructors_count.short_description = 'عدد المدرسين'


@admin.register(InstructorCourse)
class InstructorCourseAdmin(admin.ModelAdmin):
    """إدارة تعيين المدرسين للمقررات."""
    
    list_display = ['user', 'course', 'is_active', 'is_primary', 'assigned_date']
    list_filter = ['is_active', 'is_primary', 'course__major']
    search_fields = ['user__full_name', 'user__academic_id', 'course__course_name']
    ordering = ['-assigned_date']
    
    autocomplete_fields = ['user', 'course']
    readonly_fields = ['assigned_date']
