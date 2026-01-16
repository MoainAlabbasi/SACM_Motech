"""
نماذج إدارة المقررات الدراسية لمشروع S-ACM.
Course Management Models

يحتوي هذا الملف على النماذج التالية:
- Course: المقررات الدراسية
- InstructorCourse: ربط المدرسين بالمقررات
"""

import logging
from typing import List, TYPE_CHECKING

from django.db import models

if TYPE_CHECKING:
    from apps.users.models import User

logger = logging.getLogger(__name__)


class Course(models.Model):
    """
    جدول المقررات الدراسية.
    
    يخزن معلومات المقررات المتاحة في النظام.
    
    Attributes:
        course_name: اسم المقرر
        course_code: رمز المقرر (فريد)
        major: التخصص الذي يتبعه المقرر
        level: المستوى الدراسي
        description: وصف المقرر
        credit_hours: عدد الساعات المعتمدة
        is_active: حالة التفعيل
    """
    
    course_name = models.CharField(
        max_length=150,
        verbose_name="اسم المقرر"
    )
    
    course_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="رمز المقرر",
        help_text="رمز فريد للمقرر (مثال: CS101)"
    )
    
    major = models.ForeignKey(
        'users.Major',
        on_delete=models.PROTECT,
        related_name='courses',
        verbose_name="التخصص"
    )
    
    level = models.ForeignKey(
        'users.Level',
        on_delete=models.PROTECT,
        related_name='courses',
        verbose_name="المستوى"
    )
    
    description = models.TextField(
        blank=True,
        verbose_name="وصف المقرر"
    )
    
    credit_hours = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name="عدد الساعات المعتمدة"
    )
    
    syllabus = models.TextField(
        blank=True,
        verbose_name="المنهج الدراسي",
        help_text="وصف تفصيلي لمحتوى المقرر"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ آخر تحديث"
    )
    
    class Meta:
        db_table = 'courses'
        verbose_name = "مقرر"
        verbose_name_plural = "المقررات"
        unique_together = ('course_name', 'major', 'level')
        ordering = ['major', 'level', 'course_name']
        indexes = [
            models.Index(fields=['major', 'level'], name='idx_course_major_level'),
            models.Index(fields=['course_code'], name='idx_course_code'),
            models.Index(fields=['is_active'], name='idx_course_active'),
        ]
    
    def __str__(self) -> str:
        return f"{self.course_name} ({self.course_code})"
    
    def get_instructors(self) -> List['User']:
        """
        الحصول على قائمة المدرسين المعينين للمقرر.
        
        Returns:
            قائمة بكائنات المستخدمين (المدرسين)
        """
        from apps.users.models import User
        return list(
            User.objects.filter(
                instructor_courses__course=self,
                is_deleted=False
            ).select_related('role')
        )
    
    def get_files_count(self) -> int:
        """
        الحصول على عدد الملفات المرفوعة للمقرر.
        
        Returns:
            عدد الملفات النشطة
        """
        return self.lectures_files.filter(is_active=True).count()
    
    def get_students_count(self) -> int:
        """
        الحصول على عدد الطلاب المسجلين في المقرر.
        
        Returns:
            عدد الطلاب (بناءً على التخصص والمستوى)
        """
        from apps.users.models import User
        return User.objects.filter(
            major=self.major,
            level=self.level,
            is_deleted=False,
            account_status='Active'
        ).count()


class InstructorCourse(models.Model):
    """
    جدول ربط المدرسين بالمقررات (Many-to-Many).
    
    يسمح بتعيين عدة مدرسين لمقرر واحد وعدة مقررات لمدرس واحد.
    
    Attributes:
        user: المدرس
        course: المقرر
        assigned_date: تاريخ التعيين
        semester: الفصل الدراسي
        academic_year: العام الأكاديمي
        is_primary: هل هو المدرس الرئيسي؟
    """
    
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='instructor_courses',
        verbose_name="المدرس"
    )
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='instructor_courses',
        verbose_name="المقرر"
    )
    
    assigned_date = models.DateField(
        auto_now_add=True,
        verbose_name="تاريخ التعيين"
    )
    
    semester = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="الفصل الدراسي",
        help_text="مثال: الفصل الأول"
    )
    
    academic_year = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="العام الأكاديمي",
        help_text="مثال: 2025-2026"
    )
    
    is_primary = models.BooleanField(
        default=False,
        verbose_name="المدرس الرئيسي",
        help_text="هل هو المدرس الرئيسي للمقرر؟"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name="ملاحظات"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    class Meta:
        db_table = 'instructor_courses'
        unique_together = ('user', 'course', 'semester', 'academic_year')
        verbose_name = "تعيين مدرس لمقرر"
        verbose_name_plural = "تعيينات المدرسين للمقررات"
        ordering = ['-academic_year', '-semester', 'course__course_name']
        indexes = [
            models.Index(fields=['course', 'semester', 'academic_year'], name='idx_instructor_course_sem'),
            models.Index(fields=['user', 'is_active'], name='idx_instructor_user_active'),
        ]
    
    def __str__(self) -> str:
        return f"{self.user.full_name} - {self.course.course_name}"
    
    def get_semester_display(self) -> str:
        """
        الحصول على عرض الفصل الدراسي والعام.
        
        Returns:
            نص يمثل الفصل والعام الأكاديمي
        """
        if self.semester and self.academic_year:
            return f"{self.semester} - {self.academic_year}"
        return self.semester or self.academic_year or "غير محدد"
