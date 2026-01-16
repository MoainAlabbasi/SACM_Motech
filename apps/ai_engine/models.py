"""
نماذج محرك الذكاء الاصطناعي لمشروع S-ACM.
AI Engine Models

يحتوي هذا الملف على النماذج التالية:
- AICache: تخزين مؤقت لاستجابات الذكاء الاصطناعي
"""

import hashlib
import logging
from typing import Optional, Any

from django.db import models
from django.utils import timezone

logger = logging.getLogger(__name__)


class AICache(models.Model):
    """
    جدول التخزين المؤقت لاستجابات الذكاء الاصطناعي.
    
    يخزن نتائج التلخيص وتوليد الأسئلة لتقليل استدعاءات API.
    
    Attributes:
        file: الملف المرتبط
        request_type: نوع الطلب (summary, questions)
        request_hash: هاش فريد للطلب
        request_params: معاملات الطلب
        response_content: محتوى الاستجابة
        expires_at: تاريخ انتهاء الصلاحية
        hit_count: عدد مرات الاستخدام من الكاش
    """
    
    REQUEST_TYPE_CHOICES = [
        ('summary', 'ملخص'),
        ('questions', 'أسئلة'),
        ('enrichment', 'إثراء'),
        ('translation', 'ترجمة'),
    ]
    
    file = models.ForeignKey(
        'content.LectureFile',
        on_delete=models.CASCADE,
        related_name='ai_cache',
        verbose_name="الملف"
    )
    
    request_type = models.CharField(
        max_length=50,
        choices=REQUEST_TYPE_CHOICES,
        verbose_name="نوع الطلب"
    )
    
    request_hash = models.CharField(
        max_length=64,
        unique=True,
        verbose_name="هاش الطلب",
        help_text="SHA-256 hash للطلب الفريد"
    )
    
    request_params = models.JSONField(
        blank=True,
        null=True,
        verbose_name="معاملات الطلب",
        help_text="المعاملات المستخدمة في الطلب (مثل: length, question_type)"
    )
    
    response_content = models.TextField(
        verbose_name="محتوى الاستجابة"
    )
    
    response_metadata = models.JSONField(
        blank=True,
        null=True,
        verbose_name="بيانات وصفية للاستجابة",
        help_text="معلومات إضافية عن الاستجابة"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    expires_at = models.DateTimeField(
        verbose_name="تاريخ انتهاء الصلاحية"
    )
    
    hit_count = models.PositiveIntegerField(
        default=0,
        verbose_name="عدد الاستخدامات",
        help_text="عدد مرات استخدام هذا الكاش"
    )
    
    last_accessed = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر وصول"
    )
    
    # معلومات عن API
    api_tokens_used = models.PositiveIntegerField(
        default=0,
        verbose_name="عدد التوكنات المستخدمة"
    )
    
    api_response_time = models.FloatField(
        blank=True,
        null=True,
        verbose_name="زمن الاستجابة (ثانية)"
    )
    
    class Meta:
        db_table = 'ai_cache'
        verbose_name = "كاش AI"
        verbose_name_plural = "كاش الذكاء الاصطناعي"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['file', 'request_type'], name='idx_ai_cache_file_type'),
            models.Index(fields=['request_hash'], name='idx_ai_cache_hash'),
            models.Index(fields=['expires_at'], name='idx_ai_cache_expires'),
        ]
    
    def __str__(self) -> str:
        return f"{self.file.title} - {self.get_request_type_display()}"
    
    @staticmethod
    def generate_hash(
        file_id: int,
        request_type: str,
        params: Optional[dict] = None
    ) -> str:
        """
        توليد هاش فريد للطلب.
        
        Args:
            file_id: معرف الملف
            request_type: نوع الطلب
            params: معاملات الطلب
            
        Returns:
            هاش SHA-256
        """
        import json
        
        data = {
            'file_id': file_id,
            'request_type': request_type,
            'params': params or {}
        }
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def is_valid(self) -> bool:
        """
        التحقق من صلاحية الكاش.
        
        Returns:
            True إذا كان الكاش صالحاً
        """
        return timezone.now() < self.expires_at
    
    def increment_hit_count(self) -> None:
        """زيادة عداد الاستخدام."""
        self.hit_count += 1
        self.save(update_fields=['hit_count', 'last_accessed'])
    
    @classmethod
    def get_cached_response(
        cls,
        file_id: int,
        request_type: str,
        params: Optional[dict] = None
    ) -> Optional['AICache']:
        """
        الحصول على استجابة مخزنة مؤقتاً.
        
        Args:
            file_id: معرف الملف
            request_type: نوع الطلب
            params: معاملات الطلب
            
        Returns:
            كائن الكاش إذا وُجد وصالح، None بخلاف ذلك
        """
        request_hash = cls.generate_hash(file_id, request_type, params)
        
        try:
            cache = cls.objects.get(
                request_hash=request_hash,
                expires_at__gt=timezone.now()
            )
            cache.increment_hit_count()
            logger.info(f"Cache hit for file {file_id}, type: {request_type}")
            return cache
        except cls.DoesNotExist:
            logger.info(f"Cache miss for file {file_id}, type: {request_type}")
            return None
    
    @classmethod
    def set_cached_response(
        cls,
        file: 'LectureFile',
        request_type: str,
        response_content: str,
        params: Optional[dict] = None,
        cache_hours: int = 24,
        tokens_used: int = 0,
        response_time: Optional[float] = None,
        metadata: Optional[dict] = None
    ) -> 'AICache':
        """
        تخزين استجابة في الكاش.
        
        Args:
            file: كائن الملف
            request_type: نوع الطلب
            response_content: محتوى الاستجابة
            params: معاملات الطلب
            cache_hours: مدة الصلاحية بالساعات
            tokens_used: عدد التوكنات المستخدمة
            response_time: زمن الاستجابة
            metadata: بيانات وصفية إضافية
            
        Returns:
            كائن الكاش المُنشأ
        """
        from datetime import timedelta
        
        request_hash = cls.generate_hash(file.id, request_type, params)
        expires_at = timezone.now() + timedelta(hours=cache_hours)
        
        cache, created = cls.objects.update_or_create(
            request_hash=request_hash,
            defaults={
                'file': file,
                'request_type': request_type,
                'request_params': params,
                'response_content': response_content,
                'response_metadata': metadata,
                'expires_at': expires_at,
                'api_tokens_used': tokens_used,
                'api_response_time': response_time,
            }
        )
        
        action = "created" if created else "updated"
        logger.info(f"Cache {action} for file {file.id}, type: {request_type}")
        return cache
    
    @classmethod
    def cleanup_expired(cls) -> int:
        """
        حذف الكاش المنتهي الصلاحية.
        
        Returns:
            عدد السجلات المحذوفة
        """
        deleted_count, _ = cls.objects.filter(
            expires_at__lt=timezone.now()
        ).delete()
        logger.info(f"Cleaned up {deleted_count} expired cache entries")
        return deleted_count
