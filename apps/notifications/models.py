"""
نماذج نظام الإشعارات وتتبع النشاط لمشروع S-ACM.
Notification and Activity Tracking Models

يحتوي هذا الملف على النماذج التالية:
- Notification: الإشعارات
- NotificationRecipient: مستلمو الإشعارات
- UserActivity: نشاط المستخدمين
"""

import logging
from typing import List, Optional

from django.db import models
from django.utils import timezone

logger = logging.getLogger(__name__)


class Notification(models.Model):
    """
    جدول الإشعارات الأساسي.
    
    يخزن محتوى الإشعارات المرسلة من النظام أو المدرسين.
    
    Attributes:
        sender: مرسل الإشعار
        title: عنوان الإشعار
        body: محتوى الإشعار
        notification_type: نوع الإشعار
        priority: أولوية الإشعار
        expires_at: تاريخ انتهاء الصلاحية
    """
    
    NOTIFICATION_TYPE_CHOICES = [
        ('New Lecture', 'محاضرة جديدة'),
        ('Assignment Due', 'موعد تسليم تكليف'),
        ('Exam Reminder', 'تذكير باختبار'),
        ('Announcement', 'إعلان عام'),
        ('System', 'نظام'),
        ('Course Update', 'تحديث مقرر'),
        ('Grade', 'درجة'),
    ]
    
    PRIORITY_CHOICES = [
        ('Low', 'منخفضة'),
        ('Normal', 'عادية'),
        ('High', 'عالية'),
        ('Urgent', 'عاجلة'),
    ]
    
    sender = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name="المُرسِل"
    )
    
    title = models.CharField(
        max_length=255,
        verbose_name="عنوان الإشعار"
    )
    
    body = models.TextField(
        verbose_name="محتوى الإشعار"
    )
    
    notification_type = models.CharField(
        max_length=50,
        choices=NOTIFICATION_TYPE_CHOICES,
        default='Announcement',
        verbose_name="نوع الإشعار"
    )
    
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='Normal',
        verbose_name="الأولوية"
    )
    
    # ربط اختياري بمقرر أو ملف
    related_course = models.ForeignKey(
        'courses.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
        verbose_name="المقرر المرتبط"
    )
    
    related_file = models.ForeignKey(
        'content.LectureFile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
        verbose_name="الملف المرتبط"
    )
    
    # رابط خارجي اختياري
    action_url = models.URLField(
        blank=True,
        verbose_name="رابط الإجراء",
        help_text="رابط للانتقال إليه عند النقر على الإشعار"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    expires_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="تاريخ انتهاء الصلاحية"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )
    
    class Meta:
        db_table = 'notifications'
        verbose_name = "إشعار"
        verbose_name_plural = "الإشعارات"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sender', 'created_at'], name='idx_notif_sender_date'),
            models.Index(fields=['notification_type', 'priority'], name='idx_notif_type_priority'),
            models.Index(fields=['is_active', 'expires_at'], name='idx_notif_active_exp'),
        ]
    
    def __str__(self) -> str:
        return f"{self.title} ({self.get_notification_type_display()})"
    
    def is_expired(self) -> bool:
        """
        التحقق من انتهاء صلاحية الإشعار.
        
        Returns:
            True إذا انتهت صلاحية الإشعار
        """
        if not self.expires_at:
            return False
        return timezone.now() > self.expires_at
    
    def get_recipients_count(self) -> int:
        """
        الحصول على عدد المستلمين.
        
        Returns:
            عدد المستلمين
        """
        return self.recipients.count()
    
    def get_read_count(self) -> int:
        """
        الحصول على عدد من قرأوا الإشعار.
        
        Returns:
            عدد القراءات
        """
        return self.recipients.filter(is_read=True).count()


class NotificationRecipient(models.Model):
    """
    جدول مستلمي الإشعارات.
    
    يربط الإشعارات بالمستخدمين/التخصصات/المستويات المستهدفة.
    
    Attributes:
        notification: الإشعار
        user: المستخدم المستهدف (اختياري)
        level: المستوى المستهدف (اختياري)
        major: التخصص المستهدف (اختياري)
        is_read: هل تمت القراءة؟
        read_at: تاريخ القراءة
    """
    
    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name='recipients',
        verbose_name="الإشعار"
    )
    
    # يمكن استهداف مستخدم محدد أو مجموعة (تخصص/مستوى)
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='received_notifications',
        verbose_name="المستخدم المستهدف"
    )
    
    level = models.ForeignKey(
        'users.Level',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='notification_recipients',
        verbose_name="المستوى المستهدف"
    )
    
    major = models.ForeignKey(
        'users.Major',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='notification_recipients',
        verbose_name="التخصص المستهدف"
    )
    
    is_read = models.BooleanField(
        default=False,
        verbose_name="تمت القراءة"
    )
    
    read_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="تاريخ القراءة"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    class Meta:
        db_table = 'notification_recipients'
        verbose_name = "مستلم إشعار"
        verbose_name_plural = "مستلمو الإشعارات"
        indexes = [
            models.Index(fields=['notification', 'is_read'], name='idx_recipient_notif_read'),
            models.Index(fields=['user', 'is_read'], name='idx_recipient_user_read'),
            models.Index(fields=['level', 'major'], name='idx_recipient_level_major'),
        ]
    
    def __str__(self) -> str:
        target = self.user or f"{self.major}/{self.level}" if self.major or self.level else "غير محدد"
        return f"{self.notification.title} → {target}"
    
    def mark_as_read(self) -> None:
        """وضع علامة مقروء على الإشعار."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
            logger.info(f"تم قراءة الإشعار: {self.notification.title} بواسطة {self.user}")
    
    def get_target_display(self) -> str:
        """
        الحصول على وصف المستهدف.
        
        Returns:
            وصف المستهدف (مستخدم أو مجموعة)
        """
        if self.user:
            return self.user.full_name
        
        parts = []
        if self.major:
            parts.append(self.major.major_name)
        if self.level:
            parts.append(self.level.level_name)
        
        return " - ".join(parts) if parts else "الكل"


class UserActivity(models.Model):
    """
    جدول نشاط المستخدمين (لوحة التحكم والتحليلات).
    
    يسجل جميع الأنشطة المهمة في النظام.
    
    Attributes:
        user: المستخدم
        activity_type: نوع النشاط
        file: الملف المرتبط (اختياري)
        description: وصف النشاط
        ip_address: عنوان IP
        user_agent: معلومات المتصفح
    """
    
    ACTIVITY_TYPE_CHOICES = [
        ('Login', 'تسجيل دخول'),
        ('Logout', 'تسجيل خروج'),
        ('Upload', 'رفع ملف'),
        ('Download', 'تحميل ملف'),
        ('View', 'عرض محتوى'),
        ('Create', 'إنشاء'),
        ('Update', 'تحديث'),
        ('Delete', 'حذف'),
        ('AI_Summary', 'طلب ملخص AI'),
        ('AI_Questions', 'طلب أسئلة AI'),
        ('Search', 'بحث'),
        ('Profile_Update', 'تحديث الملف الشخصي'),
        ('Password_Change', 'تغيير كلمة المرور'),
    ]
    
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='activities',
        verbose_name="المستخدم"
    )
    
    activity_type = models.CharField(
        max_length=50,
        choices=ACTIVITY_TYPE_CHOICES,
        verbose_name="نوع النشاط"
    )
    
    file = models.ForeignKey(
        'content.LectureFile',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='activities',
        verbose_name="الملف المرتبط"
    )
    
    description = models.TextField(
        blank=True,
        verbose_name="وصف النشاط"
    )
    
    ip_address = models.GenericIPAddressField(
        blank=True,
        null=True,
        verbose_name="عنوان IP"
    )
    
    user_agent = models.TextField(
        blank=True,
        verbose_name="معلومات المتصفح"
    )
    
    # بيانات إضافية بصيغة JSON
    extra_data = models.JSONField(
        blank=True,
        null=True,
        verbose_name="بيانات إضافية"
    )
    
    activity_time = models.DateTimeField(
        auto_now_add=True,
        verbose_name="وقت النشاط"
    )
    
    class Meta:
        db_table = 'user_activities'
        verbose_name = "نشاط مستخدم"
        verbose_name_plural = "أنشطة المستخدمين"
        ordering = ['-activity_time']
        indexes = [
            models.Index(fields=['user', 'activity_type'], name='idx_activity_user_type'),
            models.Index(fields=['activity_time'], name='idx_activity_time'),
            models.Index(fields=['file', 'activity_type'], name='idx_activity_file_type'),
        ]
    
    def __str__(self) -> str:
        return f"{self.user.full_name} - {self.get_activity_type_display()} - {self.activity_time}"
    
    @classmethod
    def log(
        cls,
        user: 'User',
        activity_type: str,
        file: Optional['LectureFile'] = None,
        description: str = "",
        ip_address: Optional[str] = None,
        user_agent: str = "",
        extra_data: Optional[dict] = None
    ) -> 'UserActivity':
        """
        تسجيل نشاط جديد.
        
        Args:
            user: المستخدم
            activity_type: نوع النشاط
            file: الملف المرتبط (اختياري)
            description: وصف النشاط
            ip_address: عنوان IP
            user_agent: معلومات المتصفح
            extra_data: بيانات إضافية
            
        Returns:
            كائن النشاط المُنشأ
        """
        activity = cls.objects.create(
            user=user,
            activity_type=activity_type,
            file=file,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent,
            extra_data=extra_data
        )
        logger.info(f"تم تسجيل نشاط: {activity_type} للمستخدم {user.academic_id}")
        return activity
