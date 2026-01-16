"""
نماذج إدارة المحتوى التعليمي لمشروع S-ACM.
Content Management Models

يحتوي هذا الملف على النماذج التالية:
- LectureFile: ملفات المحاضرات والمواد التعليمية
"""

import logging
import os
from typing import Optional

from django.db import models
from django.db.models import F

logger = logging.getLogger(__name__)


def lecture_file_upload_path(instance: 'LectureFile', filename: str) -> str:
    """
    تحديد مسار رفع الملفات.
    
    Args:
        instance: كائن الملف
        filename: اسم الملف الأصلي
        
    Returns:
        المسار الكامل للملف
    """
    # تنظيم الملفات حسب التخصص/المستوى/المقرر
    return os.path.join(
        'lectures',
        str(instance.course.major_id),
        str(instance.course.level_id),
        str(instance.course_id),
        filename
    )


class LectureFile(models.Model):
    """
    جدول ملفات المحاضرات والمواد التعليمية.
    
    يخزن جميع الملفات المرفوعة من قبل المدرسين.
    
    Attributes:
        course: المقرر المرتبط
        uploader: المستخدم الذي رفع الملف
        title: عنوان الملف
        file: الملف نفسه
        file_type: نوع الملف (محاضرة، ملخص، اختبار...)
        file_size: حجم الملف بالبايت
        description: وصف الملف
        is_visible: مرئي للطلاب؟
        download_count: عدد التحميلات
    """
    
    FILE_TYPE_CHOICES = [
        ('Lecture', 'محاضرة'),
        ('Summary', 'ملخص'),
        ('Exam', 'اختبار'),
        ('Lab', 'معمل'),
        ('Assignment', 'تكليف'),
        ('Reference', 'مرجع'),
        ('Slides', 'شرائح عرض'),
        ('Other', 'أخرى'),
    ]
    
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='lectures_files',
        verbose_name="المقرر"
    )
    
    uploader = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='uploaded_files',
        verbose_name="المُحمِّل"
    )
    
    title = models.CharField(
        max_length=255,
        verbose_name="عنوان الملف"
    )
    
    file = models.FileField(
        upload_to=lecture_file_upload_path,
        verbose_name="الملف"
    )
    
    file_type = models.CharField(
        max_length=50,
        choices=FILE_TYPE_CHOICES,
        default='Lecture',
        verbose_name="نوع الملف"
    )
    
    file_size = models.BigIntegerField(
        blank=True,
        null=True,
        verbose_name="حجم الملف (بايت)"
    )
    
    file_extension = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="امتداد الملف"
    )
    
    original_filename = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="اسم الملف الأصلي"
    )
    
    description = models.TextField(
        blank=True,
        verbose_name="وصف الملف"
    )
    
    upload_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الرفع"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ آخر تحديث"
    )
    
    is_visible = models.BooleanField(
        default=True,
        verbose_name="مرئي للطلاب",
        help_text="هل يظهر الملف للطلاب؟"
    )
    
    download_count = models.PositiveIntegerField(
        default=0,
        verbose_name="عدد التحميلات"
    )
    
    view_count = models.PositiveIntegerField(
        default=0,
        verbose_name="عدد المشاهدات"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط",
        help_text="حذف ناعم (Soft Delete)"
    )
    
    # للتكامل مع الذكاء الاصطناعي
    is_ai_processed = models.BooleanField(
        default=False,
        verbose_name="تمت معالجته بالذكاء الاصطناعي"
    )
    
    extracted_text = models.TextField(
        blank=True,
        verbose_name="النص المستخرج",
        help_text="النص المستخرج من الملف للمعالجة بالذكاء الاصطناعي"
    )
    
    class Meta:
        db_table = 'lectures_files'
        verbose_name = "ملف محاضرة"
        verbose_name_plural = "ملفات المحاضرات"
        ordering = ['-upload_date']
        indexes = [
            models.Index(fields=['course', 'upload_date'], name='idx_file_course_date'),
            models.Index(fields=['uploader', 'is_active'], name='idx_file_uploader_active'),
            models.Index(fields=['file_type', 'is_visible'], name='idx_file_type_visible'),
            models.Index(fields=['course', 'file_type', 'is_visible'], name='idx_file_course_type_vis'),
            models.Index(fields=['is_ai_processed'], name='idx_file_ai_processed'),
        ]
    
    def __str__(self) -> str:
        return f"{self.title} ({self.course.course_name})"
    
    def save(self, *args, **kwargs):
        """حفظ الملف مع استخراج المعلومات الإضافية."""
        if self.file:
            # استخراج الامتداد
            if not self.file_extension:
                _, ext = os.path.splitext(self.file.name)
                self.file_extension = ext.lower()
            
            # حفظ اسم الملف الأصلي
            if not self.original_filename:
                self.original_filename = os.path.basename(self.file.name)
            
            # حفظ حجم الملف
            if not self.file_size and hasattr(self.file, 'size'):
                self.file_size = self.file.size
        
        super().save(*args, **kwargs)
    
    def increment_download_count(self) -> None:
        """
        زيادة عداد التحميلات بشكل آمن.
        
        يستخدم F() لتجنب مشاكل التزامن.
        """
        LectureFile.objects.filter(pk=self.pk).update(
            download_count=F('download_count') + 1
        )
        self.refresh_from_db(fields=['download_count'])
        logger.info(f"تم تحميل الملف: {self.title} (ID: {self.pk})")
    
    def increment_view_count(self) -> None:
        """
        زيادة عداد المشاهدات بشكل آمن.
        """
        LectureFile.objects.filter(pk=self.pk).update(
            view_count=F('view_count') + 1
        )
        self.refresh_from_db(fields=['view_count'])
    
    def get_file_size_display(self) -> str:
        """
        الحصول على حجم الملف بتنسيق قابل للقراءة.
        
        Returns:
            حجم الملف (مثال: "2.5 MB")
        """
        if not self.file_size:
            return "غير معروف"
        
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    
    def soft_delete(self) -> None:
        """حذف ناعم للملف."""
        self.is_active = False
        self.is_visible = False
        self.save(update_fields=['is_active', 'is_visible', 'updated_at'])
        logger.info(f"تم حذف الملف (ناعم): {self.title} (ID: {self.pk})")
    
    def get_file_icon(self) -> str:
        """
        الحصول على أيقونة الملف بناءً على الامتداد.
        
        Returns:
            اسم أيقونة Bootstrap Icons
        """
        icon_map = {
            '.pdf': 'bi-file-earmark-pdf',
            '.doc': 'bi-file-earmark-word',
            '.docx': 'bi-file-earmark-word',
            '.ppt': 'bi-file-earmark-ppt',
            '.pptx': 'bi-file-earmark-ppt',
            '.xls': 'bi-file-earmark-excel',
            '.xlsx': 'bi-file-earmark-excel',
            '.zip': 'bi-file-earmark-zip',
            '.rar': 'bi-file-earmark-zip',
            '.jpg': 'bi-file-earmark-image',
            '.jpeg': 'bi-file-earmark-image',
            '.png': 'bi-file-earmark-image',
            '.txt': 'bi-file-earmark-text',
        }
        return icon_map.get(self.file_extension, 'bi-file-earmark')
