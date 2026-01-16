"""
خدمات نظام الإشعارات لمشروع S-ACM.
Notification Services

يحتوي هذا الملف على الخدمات التالية:
- NotificationService: خدمات إدارة الإشعارات
"""

import logging
from datetime import timedelta
from typing import Optional, Tuple, List, Dict, Any

from django.db import transaction
from django.db.models import QuerySet, Q
from django.utils import timezone

from .models import Notification, NotificationRecipient, UserActivity
from apps.users.models import User, Major, Level

logger = logging.getLogger(__name__)


class NotificationService:
    """
    خدمات إدارة الإشعارات.
    
    توفر وظائف إنشاء، إرسال، وإدارة الإشعارات.
    """
    
    @classmethod
    @transaction.atomic
    def create_notification(
        cls,
        sender: User,
        title: str,
        body: str,
        notification_type: str = 'Announcement',
        priority: str = 'Normal',
        recipients_type: str = 'all',
        recipient_ids: Optional[List[int]] = None,
        major_id: Optional[int] = None,
        level_id: Optional[int] = None,
        course_id: Optional[int] = None,
        file_id: Optional[int] = None,
        action_url: str = "",
        expires_in_days: Optional[int] = None
    ) -> Tuple[Optional[Notification], str]:
        """
        إنشاء إشعار جديد.
        
        Args:
            sender: مرسل الإشعار
            title: عنوان الإشعار
            body: محتوى الإشعار
            notification_type: نوع الإشعار
            priority: أولوية الإشعار
            recipients_type: نوع المستلمين ('all', 'specific', 'major_level')
            recipient_ids: قائمة معرفات المستلمين (إذا كان النوع 'specific')
            major_id: معرف التخصص (إذا كان النوع 'major_level')
            level_id: معرف المستوى (إذا كان النوع 'major_level')
            course_id: معرف المقرر المرتبط (اختياري)
            file_id: معرف الملف المرتبط (اختياري)
            action_url: رابط الإجراء (اختياري)
            expires_in_days: مدة الصلاحية بالأيام (اختياري)
            
        Returns:
            Tuple[Notification أو None, رسالة النتيجة]
        """
        # التحقق من الصلاحية
        if not sender.has_permission('can_send_notification'):
            return None, "ليس لديك صلاحية إرسال الإشعارات"
        
        # إنشاء الإشعار
        expires_at = None
        if expires_in_days:
            expires_at = timezone.now() + timedelta(days=expires_in_days)
        
        notification = Notification.objects.create(
            sender=sender,
            title=title,
            body=body,
            notification_type=notification_type,
            priority=priority,
            related_course_id=course_id,
            related_file_id=file_id,
            action_url=action_url,
            expires_at=expires_at
        )
        
        # إنشاء سجلات المستلمين
        recipients_count = cls._create_recipients(
            notification=notification,
            recipients_type=recipients_type,
            recipient_ids=recipient_ids,
            major_id=major_id,
            level_id=level_id
        )
        
        logger.info(
            f"تم إنشاء إشعار جديد: {title} "
            f"(ID: {notification.id}, المستلمون: {recipients_count})"
        )
        
        return notification, f"تم إرسال الإشعار إلى {recipients_count} مستلم"
    
    @classmethod
    def _create_recipients(
        cls,
        notification: Notification,
        recipients_type: str,
        recipient_ids: Optional[List[int]] = None,
        major_id: Optional[int] = None,
        level_id: Optional[int] = None
    ) -> int:
        """
        إنشاء سجلات المستلمين.
        
        Returns:
            عدد المستلمين
        """
        recipients = []
        
        if recipients_type == 'specific' and recipient_ids:
            # مستلمون محددون
            for user_id in recipient_ids:
                recipients.append(
                    NotificationRecipient(
                        notification=notification,
                        user_id=user_id
                    )
                )
        
        elif recipients_type == 'major_level':
            # تخصص ومستوى معين
            if major_id and level_id:
                recipients.append(
                    NotificationRecipient(
                        notification=notification,
                        major_id=major_id,
                        level_id=level_id
                    )
                )
            elif major_id:
                recipients.append(
                    NotificationRecipient(
                        notification=notification,
                        major_id=major_id
                    )
                )
            elif level_id:
                recipients.append(
                    NotificationRecipient(
                        notification=notification,
                        level_id=level_id
                    )
                )
        
        else:
            # جميع المستخدمين (إشعار عام)
            recipients.append(
                NotificationRecipient(notification=notification)
            )
        
        NotificationRecipient.objects.bulk_create(recipients)
        return len(recipients)
    
    @staticmethod
    def get_user_notifications(
        user: User,
        unread_only: bool = False,
        limit: Optional[int] = None
    ) -> QuerySet:
        """
        الحصول على إشعارات مستخدم.
        
        Args:
            user: المستخدم
            unread_only: غير المقروءة فقط؟
            limit: عدد الإشعارات (اختياري)
            
        Returns:
            QuerySet بالإشعارات
        """
        # الإشعارات الموجهة للمستخدم مباشرة
        direct_filter = Q(recipients__user=user)
        
        # الإشعارات الموجهة لتخصصه ومستواه
        if user.major and user.level:
            group_filter = Q(
                recipients__major=user.major,
                recipients__level=user.level
            )
        elif user.major:
            group_filter = Q(recipients__major=user.major)
        elif user.level:
            group_filter = Q(recipients__level=user.level)
        else:
            group_filter = Q()
        
        # الإشعارات العامة (بدون مستلم محدد)
        general_filter = Q(
            recipients__user__isnull=True,
            recipients__major__isnull=True,
            recipients__level__isnull=True
        )
        
        filters = Q(is_active=True) & (direct_filter | group_filter | general_filter)
        
        # استبعاد المنتهية الصلاحية
        filters &= (Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now()))
        
        queryset = Notification.objects.filter(filters).select_related(
            'sender', 'related_course', 'related_file'
        ).distinct().order_by('-created_at')
        
        if unread_only:
            # فلترة غير المقروءة
            read_notifications = NotificationRecipient.objects.filter(
                user=user,
                is_read=True
            ).values_list('notification_id', flat=True)
            queryset = queryset.exclude(id__in=read_notifications)
        
        if limit:
            queryset = queryset[:limit]
        
        return queryset
    
    @staticmethod
    def get_unread_count(user: User) -> int:
        """
        الحصول على عدد الإشعارات غير المقروءة.
        
        Args:
            user: المستخدم
            
        Returns:
            عدد الإشعارات غير المقروءة
        """
        return NotificationService.get_user_notifications(
            user, unread_only=True
        ).count()
    
    @classmethod
    def mark_as_read(
        cls,
        notification_id: int,
        user: User
    ) -> Tuple[bool, str]:
        """
        وضع علامة مقروء على إشعار.
        
        Args:
            notification_id: معرف الإشعار
            user: المستخدم
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        # البحث عن سجل المستلم أو إنشاؤه
        recipient, created = NotificationRecipient.objects.get_or_create(
            notification_id=notification_id,
            user=user,
            defaults={'is_read': True, 'read_at': timezone.now()}
        )
        
        if not created and not recipient.is_read:
            recipient.mark_as_read()
        
        return True, "تم وضع علامة مقروء"
    
    @classmethod
    def mark_all_as_read(cls, user: User) -> int:
        """
        وضع علامة مقروء على جميع الإشعارات.
        
        Args:
            user: المستخدم
            
        Returns:
            عدد الإشعارات المُحدّثة
        """
        updated = NotificationRecipient.objects.filter(
            user=user,
            is_read=False
        ).update(is_read=True, read_at=timezone.now())
        
        logger.info(f"تم قراءة {updated} إشعار للمستخدم {user.academic_id}")
        return updated
    
    @classmethod
    @transaction.atomic
    def delete_notification(
        cls,
        notification_id: int,
        user: User
    ) -> Tuple[bool, str]:
        """
        حذف إشعار.
        
        Args:
            notification_id: معرف الإشعار
            user: المستخدم الذي يحذف
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        try:
            notification = Notification.objects.get(id=notification_id)
        except Notification.DoesNotExist:
            return False, "الإشعار غير موجود"
        
        # التحقق من الصلاحية (المرسل أو المدير)
        if notification.sender != user and not user.has_permission('can_delete_any_notification'):
            return False, "ليس لديك صلاحية حذف هذا الإشعار"
        
        notification.is_active = False
        notification.save(update_fields=['is_active'])
        
        logger.info(f"تم حذف الإشعار: {notification_id}")
        return True, "تم حذف الإشعار بنجاح"
    
    @classmethod
    def send_file_notification(
        cls,
        file: 'LectureFile',
        sender: User
    ) -> Tuple[Optional[Notification], str]:
        """
        إرسال إشعار عند رفع ملف جديد.
        
        Args:
            file: الملف المرفوع
            sender: المرسل (عادة المدرس)
            
        Returns:
            Tuple[Notification أو None, رسالة النتيجة]
        """
        return cls.create_notification(
            sender=sender,
            title=f"ملف جديد: {file.title}",
            body=f"تم رفع ملف جديد في مقرر {file.course.course_name}",
            notification_type='New Lecture',
            priority='Normal',
            recipients_type='major_level',
            major_id=file.course.major_id,
            level_id=file.course.level_id,
            course_id=file.course_id,
            file_id=file.id,
            action_url=f"/content/files/{file.id}/"
        )


class ActivityService:
    """
    خدمات تتبع النشاط.
    
    توفر وظائف تسجيل واسترجاع أنشطة المستخدمين.
    """
    
    @staticmethod
    def log_activity(
        user: User,
        activity_type: str,
        file: Optional['LectureFile'] = None,
        description: str = "",
        ip_address: Optional[str] = None,
        user_agent: str = "",
        extra_data: Optional[dict] = None
    ) -> UserActivity:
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
        return UserActivity.log(
            user=user,
            activity_type=activity_type,
            file=file,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent,
            extra_data=extra_data
        )
    
    @staticmethod
    def get_user_activities(
        user: User,
        activity_type: Optional[str] = None,
        limit: int = 50
    ) -> QuerySet:
        """
        الحصول على أنشطة مستخدم.
        
        Args:
            user: المستخدم
            activity_type: نوع النشاط (اختياري)
            limit: عدد الأنشطة
            
        Returns:
            QuerySet بالأنشطة
        """
        filters = Q(user=user)
        
        if activity_type:
            filters &= Q(activity_type=activity_type)
        
        return UserActivity.objects.filter(filters).select_related(
            'file', 'file__course'
        ).order_by('-activity_time')[:limit]
    
    @staticmethod
    def get_file_activities(
        file_id: int,
        limit: int = 50
    ) -> QuerySet:
        """
        الحصول على أنشطة ملف.
        
        Args:
            file_id: معرف الملف
            limit: عدد الأنشطة
            
        Returns:
            QuerySet بالأنشطة
        """
        return UserActivity.objects.filter(
            file_id=file_id
        ).select_related('user').order_by('-activity_time')[:limit]
    
    @staticmethod
    def get_activity_statistics(
        days: int = 30,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        الحصول على إحصائيات النشاط.
        
        Args:
            days: عدد الأيام
            user_id: معرف المستخدم (اختياري)
            
        Returns:
            قاموس بالإحصائيات
        """
        from django.db.models import Count
        from django.db.models.functions import TruncDate
        
        start_date = timezone.now() - timedelta(days=days)
        filters = Q(activity_time__gte=start_date)
        
        if user_id:
            filters &= Q(user_id=user_id)
        
        # إحصائيات حسب النوع
        by_type = UserActivity.objects.filter(filters).values(
            'activity_type'
        ).annotate(count=Count('id')).order_by('-count')
        
        # إحصائيات حسب اليوم
        by_day = UserActivity.objects.filter(filters).annotate(
            date=TruncDate('activity_time')
        ).values('date').annotate(count=Count('id')).order_by('date')
        
        # إجمالي الأنشطة
        total = UserActivity.objects.filter(filters).count()
        
        return {
            'total': total,
            'by_type': list(by_type),
            'by_day': list(by_day),
            'period_days': days
        }
