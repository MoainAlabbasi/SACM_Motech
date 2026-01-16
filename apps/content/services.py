"""
خدمات إدارة المحتوى التعليمي لمشروع S-ACM.
Content Management Services

يحتوي هذا الملف على الخدمات التالية:
- FileService: خدمات إدارة الملفات
"""

import logging
import os
from typing import Optional, Tuple, List, Dict, Any

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.db.models import QuerySet, Q

from .models import LectureFile
from apps.notifications.models import UserActivity

logger = logging.getLogger(__name__)


class FileService:
    """
    خدمات إدارة الملفات.
    
    توفر وظائف رفع، تحميل، حذف، والبحث عن الملفات.
    """
    
    @staticmethod
    def validate_file(file: UploadedFile) -> Tuple[bool, str]:
        """
        التحقق من صلاحية الملف.
        
        Args:
            file: الملف المرفوع
            
        Returns:
            Tuple[صالح/غير صالح, رسالة النتيجة]
        """
        # التحقق من الحجم
        max_size = getattr(settings, 'MAX_FILE_SIZE', 50 * 1024 * 1024)
        if file.size > max_size:
            return False, f"حجم الملف يتجاوز الحد المسموح ({max_size // (1024*1024)} MB)"
        
        # التحقق من الامتداد
        allowed_extensions = getattr(
            settings,
            'ALLOWED_FILE_EXTENSIONS',
            ['.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.txt', '.zip']
        )
        
        _, ext = os.path.splitext(file.name)
        if ext.lower() not in allowed_extensions:
            return False, f"نوع الملف غير مسموح. الأنواع المسموحة: {', '.join(allowed_extensions)}"
        
        return True, "الملف صالح"
    
    @classmethod
    @transaction.atomic
    def upload_file(
        cls,
        file: UploadedFile,
        course_id: int,
        uploader: 'User',
        title: str,
        file_type: str = 'Lecture',
        description: str = "",
        is_visible: bool = True,
        ip_address: Optional[str] = None
    ) -> Tuple[Optional[LectureFile], str]:
        """
        رفع ملف جديد.
        
        Args:
            file: الملف المرفوع
            course_id: معرف المقرر
            uploader: المستخدم الذي يرفع الملف
            title: عنوان الملف
            file_type: نوع الملف
            description: وصف الملف
            is_visible: مرئي للطلاب؟
            ip_address: عنوان IP
            
        Returns:
            Tuple[LectureFile أو None, رسالة النتيجة]
        """
        # التحقق من الملف
        is_valid, message = cls.validate_file(file)
        if not is_valid:
            return None, message
        
        # التحقق من الصلاحية
        if not uploader.has_permission('can_upload_file'):
            return None, "ليس لديك صلاحية رفع الملفات"
        
        # التحقق من المقرر
        from apps.courses.models import Course
        try:
            course = Course.objects.get(id=course_id, is_active=True)
        except Course.DoesNotExist:
            return None, "المقرر غير موجود"
        
        # التحقق من أن المدرس مُعيّن للمقرر
        if uploader.role and uploader.role.role_name == 'Instructor':
            if not course.instructor_courses.filter(user=uploader, is_active=True).exists():
                return None, "لست مُعيّناً لهذا المقرر"
        
        # إنشاء الملف
        lecture_file = LectureFile.objects.create(
            course=course,
            uploader=uploader,
            title=title,
            file=file,
            file_type=file_type,
            description=description,
            is_visible=is_visible
        )
        
        # تسجيل النشاط
        UserActivity.log(
            user=uploader,
            activity_type='Upload',
            file=lecture_file,
            description=f"رفع ملف: {title}",
            ip_address=ip_address
        )
        
        logger.info(f"تم رفع ملف جديد: {title} (ID: {lecture_file.id})")
        return lecture_file, "تم رفع الملف بنجاح"
    
    @classmethod
    def download_file(
        cls,
        file_id: int,
        user: 'User',
        ip_address: Optional[str] = None
    ) -> Tuple[Optional[LectureFile], str]:
        """
        تحميل ملف.
        
        Args:
            file_id: معرف الملف
            user: المستخدم الذي يحمّل الملف
            ip_address: عنوان IP
            
        Returns:
            Tuple[LectureFile أو None, رسالة النتيجة]
        """
        try:
            lecture_file = LectureFile.objects.select_related(
                'course', 'course__major', 'course__level'
            ).get(id=file_id, is_active=True)
        except LectureFile.DoesNotExist:
            return None, "الملف غير موجود"
        
        # التحقق من الصلاحية
        if not cls._can_access_file(user, lecture_file):
            return None, "ليس لديك صلاحية الوصول لهذا الملف"
        
        # زيادة عداد التحميلات
        lecture_file.increment_download_count()
        
        # تسجيل النشاط
        UserActivity.log(
            user=user,
            activity_type='Download',
            file=lecture_file,
            description=f"تحميل ملف: {lecture_file.title}",
            ip_address=ip_address
        )
        
        return lecture_file, "تم التحميل بنجاح"
    
    @classmethod
    @transaction.atomic
    def delete_file(
        cls,
        file_id: int,
        user: 'User',
        hard_delete: bool = False
    ) -> Tuple[bool, str]:
        """
        حذف ملف.
        
        Args:
            file_id: معرف الملف
            user: المستخدم الذي يحذف الملف
            hard_delete: حذف نهائي؟
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        try:
            lecture_file = LectureFile.objects.get(id=file_id)
        except LectureFile.DoesNotExist:
            return False, "الملف غير موجود"
        
        # التحقق من الصلاحية
        can_delete = (
            user.has_permission('can_delete_any_file') or
            (lecture_file.uploader == user and user.has_permission('can_delete_own_file'))
        )
        
        if not can_delete:
            return False, "ليس لديك صلاحية حذف هذا الملف"
        
        if hard_delete:
            # حذف الملف الفعلي من التخزين
            if lecture_file.file:
                lecture_file.file.delete(save=False)
            lecture_file.delete()
            logger.info(f"تم حذف الملف نهائياً: {file_id}")
        else:
            lecture_file.soft_delete()
        
        return True, "تم حذف الملف بنجاح"
    
    @classmethod
    def update_file(
        cls,
        file_id: int,
        user: 'User',
        **kwargs
    ) -> Tuple[bool, str]:
        """
        تحديث معلومات ملف.
        
        Args:
            file_id: معرف الملف
            user: المستخدم الذي يحدّث الملف
            **kwargs: الحقول المراد تحديثها
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        try:
            lecture_file = LectureFile.objects.get(id=file_id, is_active=True)
        except LectureFile.DoesNotExist:
            return False, "الملف غير موجود"
        
        # التحقق من الصلاحية
        can_edit = (
            user.has_permission('can_delete_any_file') or
            (lecture_file.uploader == user and user.has_permission('can_edit_own_file'))
        )
        
        if not can_edit:
            return False, "ليس لديك صلاحية تعديل هذا الملف"
        
        allowed_fields = ['title', 'description', 'file_type', 'is_visible']
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                setattr(lecture_file, field, value)
        
        lecture_file.save()
        logger.info(f"تم تحديث الملف: {file_id}")
        return True, "تم تحديث الملف بنجاح"
    
    @staticmethod
    def get_course_files(
        course_id: int,
        user: 'User',
        file_type: Optional[str] = None
    ) -> QuerySet:
        """
        الحصول على ملفات مقرر.
        
        Args:
            course_id: معرف المقرر
            user: المستخدم الذي يطلب الملفات
            file_type: نوع الملفات (اختياري)
            
        Returns:
            QuerySet بالملفات
        """
        filters = Q(course_id=course_id, is_active=True)
        
        # الطلاب يرون فقط الملفات المرئية
        if user.role and user.role.role_name == 'Student':
            filters &= Q(is_visible=True)
        
        if file_type:
            filters &= Q(file_type=file_type)
        
        return LectureFile.objects.filter(filters).select_related(
            'uploader', 'course'
        ).order_by('-upload_date')
    
    @staticmethod
    def search_files(
        query: str,
        user: 'User',
        course_id: Optional[int] = None,
        file_type: Optional[str] = None
    ) -> QuerySet:
        """
        البحث في الملفات.
        
        Args:
            query: نص البحث
            user: المستخدم الذي يبحث
            course_id: معرف المقرر (اختياري)
            file_type: نوع الملفات (اختياري)
            
        Returns:
            QuerySet بالنتائج
        """
        filters = Q(is_active=True)
        filters &= Q(title__icontains=query) | Q(description__icontains=query)
        
        # الطلاب يرون فقط الملفات المرئية
        if user.role and user.role.role_name == 'Student':
            filters &= Q(is_visible=True)
            # وفقط في تخصصهم ومستواهم
            if user.major and user.level:
                filters &= Q(course__major=user.major, course__level=user.level)
        
        if course_id:
            filters &= Q(course_id=course_id)
        
        if file_type:
            filters &= Q(file_type=file_type)
        
        return LectureFile.objects.filter(filters).select_related(
            'uploader', 'course', 'course__major', 'course__level'
        ).order_by('-upload_date')
    
    @staticmethod
    def get_recent_files(
        user: 'User',
        limit: int = 10
    ) -> QuerySet:
        """
        الحصول على أحدث الملفات.
        
        Args:
            user: المستخدم
            limit: عدد الملفات
            
        Returns:
            QuerySet بالملفات
        """
        filters = Q(is_active=True, is_visible=True)
        
        # الطلاب يرون فقط ملفات تخصصهم ومستواهم
        if user.role and user.role.role_name == 'Student':
            if user.major and user.level:
                filters &= Q(course__major=user.major, course__level=user.level)
        
        return LectureFile.objects.filter(filters).select_related(
            'uploader', 'course'
        ).order_by('-upload_date')[:limit]
    
    @staticmethod
    def get_file_statistics(course_id: Optional[int] = None) -> Dict[str, Any]:
        """
        الحصول على إحصائيات الملفات.
        
        Args:
            course_id: معرف المقرر (اختياري)
            
        Returns:
            قاموس بالإحصائيات
        """
        from django.db.models import Sum, Count
        
        filters = Q(is_active=True)
        if course_id:
            filters &= Q(course_id=course_id)
        
        stats = LectureFile.objects.filter(filters).aggregate(
            total_files=Count('id'),
            total_downloads=Sum('download_count'),
            total_views=Sum('view_count'),
            total_size=Sum('file_size')
        )
        
        # إحصائيات حسب النوع
        by_type = LectureFile.objects.filter(filters).values(
            'file_type'
        ).annotate(count=Count('id')).order_by('-count')
        
        stats['by_type'] = list(by_type)
        
        return stats
    
    @staticmethod
    def _can_access_file(user: 'User', lecture_file: LectureFile) -> bool:
        """
        التحقق من إمكانية وصول المستخدم للملف.
        
        Args:
            user: المستخدم
            lecture_file: الملف
            
        Returns:
            True إذا كان يمكنه الوصول
        """
        # المديرون يمكنهم الوصول لكل شيء
        if user.is_superuser or user.has_permission('can_view_all_files'):
            return True
        
        # المدرسون يمكنهم الوصول لملفات مقرراتهم
        if user.role and user.role.role_name == 'Instructor':
            return lecture_file.course.instructor_courses.filter(
                user=user, is_active=True
            ).exists()
        
        # الطلاب يمكنهم الوصول للملفات المرئية في تخصصهم ومستواهم
        if user.role and user.role.role_name == 'Student':
            if not lecture_file.is_visible:
                return False
            return (
                lecture_file.course.major == user.major and
                lecture_file.course.level == user.level
            )
        
        return False
