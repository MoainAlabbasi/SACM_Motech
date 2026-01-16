"""
نماذج إدارة المستخدمين والصلاحيات لمشروع S-ACM.
User Management and RBAC Models

يحتوي هذا الملف على النماذج التالية:
- Role: الأدوار (Admin, Instructor, Student)
- Permission: الصلاحيات
- RolePermission: ربط الأدوار بالصلاحيات
- Major: التخصصات الأكاديمية
- Level: المستويات الدراسية
- User: المستخدمون (نموذج مخصص)
- VerificationCode: رموز التحقق
- PasswordResetToken: رموز إعادة تعيين كلمة المرور
"""

import logging
from typing import List, Optional

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

logger = logging.getLogger(__name__)


class Role(models.Model):
    """
    جدول الأدوار (Admin, Instructor, Student).
    
    يحدد نوع المستخدم وصلاحياته الأساسية في النظام.
    
    Attributes:
        role_name: اسم الدور (فريد)
        description: وصف تفصيلي للدور
        is_active: حالة تفعيل الدور
        created_at: تاريخ الإنشاء
        updated_at: تاريخ آخر تحديث
    """
    
    role_name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="اسم الدور",
        help_text="اسم الدور الفريد في النظام"
    )
    description = models.TextField(
        blank=True,
        verbose_name="وصف الدور",
        help_text="وصف تفصيلي لمهام وصلاحيات هذا الدور"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط",
        help_text="هل الدور مفعّل؟"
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
        db_table = 'roles'
        verbose_name = "دور"
        verbose_name_plural = "الأدوار"
        ordering = ['role_name']
    
    def __str__(self) -> str:
        return self.role_name
    
    def get_permissions(self) -> List[str]:
        """
        الحصول على قائمة بأسماء صلاحيات هذا الدور.
        
        Returns:
            قائمة بأسماء الصلاحيات
        """
        return list(
            self.role_permissions.values_list(
                'permission__permission_name',
                flat=True
            )
        )


class Permission(models.Model):
    """
    جدول الصلاحيات (can_upload_file, can_send_notification...).
    
    يحدد الإجراءات التي يمكن للأدوار القيام بها في النظام.
    
    Attributes:
        permission_name: اسم الصلاحية البرمجي (فريد)
        description: وصف الصلاحية
        category: تصنيف الصلاحية
    """
    
    CATEGORY_CHOICES = [
        ('content', 'إدارة المحتوى'),
        ('admin', 'الإدارة'),
        ('ai', 'الذكاء الاصطناعي'),
        ('communication', 'التواصل'),
        ('analytics', 'التحليلات'),
    ]
    
    permission_name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="اسم الصلاحية",
        help_text="اسم الصلاحية البرمجي (مثال: can_upload_file)"
    )
    description = models.TextField(
        blank=True,
        verbose_name="وصف الصلاحية",
        help_text="وصف إنساني للصلاحية"
    )
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default='content',
        verbose_name="التصنيف"
    )
    
    class Meta:
        db_table = 'permissions'
        verbose_name = "صلاحية"
        verbose_name_plural = "الصلاحيات"
        ordering = ['category', 'permission_name']
    
    def __str__(self) -> str:
        return f"{self.get_category_display()} - {self.permission_name}"


class RolePermission(models.Model):
    """
    جدول ربط الأدوار بالصلاحيات (Many-to-Many).
    
    يسمح بتعيين صلاحيات مخصصة لكل دور.
    
    Attributes:
        role: الدور
        permission: الصلاحية
        granted_at: تاريخ منح الصلاحية
        granted_by: المستخدم الذي منح الصلاحية
    """
    
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='role_permissions',
        verbose_name="الدور"
    )
    permission = models.ForeignKey(
        Permission,
        on_delete=models.CASCADE,
        related_name='role_permissions',
        verbose_name="الصلاحية"
    )
    granted_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ المنح"
    )
    
    class Meta:
        db_table = 'role_permissions'
        unique_together = ('role', 'permission')
        verbose_name = "ربط دور-صلاحية"
        verbose_name_plural = "ربط الأدوار بالصلاحيات"
    
    def __str__(self) -> str:
        return f"{self.role.role_name} - {self.permission.permission_name}"


class Major(models.Model):
    """
    جدول التخصصات الأكاديمية.
    
    يخزن التخصصات المتاحة في النظام.
    
    Attributes:
        major_name: اسم التخصص
        major_code: رمز التخصص
        description: وصف التخصص
        is_active: حالة التفعيل
    """
    
    major_name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="اسم التخصص"
    )
    major_code = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        null=True,
        verbose_name="رمز التخصص",
        help_text="رمز مختصر للتخصص (مثال: CS, IT)"
    )
    description = models.TextField(
        blank=True,
        verbose_name="وصف التخصص"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    class Meta:
        db_table = 'majors'
        verbose_name = "تخصص"
        verbose_name_plural = "التخصصات"
        ordering = ['major_name']
    
    def __str__(self) -> str:
        if self.major_code:
            return f"{self.major_name} ({self.major_code})"
        return self.major_name


class Level(models.Model):
    """
    جدول المستويات الدراسية.
    
    يخزن المستويات الدراسية المتاحة.
    
    Attributes:
        level_name: اسم المستوى
        level_number: رقم المستوى (للترتيب)
        description: وصف المستوى
    """
    
    level_name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="اسم المستوى",
        help_text="مثال: المستوى الأول"
    )
    level_number = models.PositiveIntegerField(
        unique=True,
        verbose_name="رقم المستوى",
        help_text="رقم للترتيب (1, 2, 3...)"
    )
    description = models.TextField(
        blank=True,
        verbose_name="وصف المستوى"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )
    
    class Meta:
        db_table = 'levels'
        verbose_name = "مستوى"
        verbose_name_plural = "المستويات"
        ordering = ['level_number']
    
    def __str__(self) -> str:
        return f"{self.level_name} ({self.level_number})"


class UserManager(BaseUserManager):
    """
    مدير نموذج المستخدم المخصص.
    
    يوفر طرق إنشاء المستخدمين العاديين والمديرين.
    """
    
    def create_user(
        self,
        academic_id: str,
        email: str,
        full_name: str,
        password: Optional[str] = None,
        **extra_fields
    ) -> 'User':
        """
        إنشاء مستخدم عادي.
        
        Args:
            academic_id: الرقم الأكاديمي/الوظيفي
            email: البريد الإلكتروني
            full_name: الاسم الكامل
            password: كلمة المرور
            **extra_fields: حقول إضافية
            
        Returns:
            كائن المستخدم المُنشأ
            
        Raises:
            ValueError: إذا كان الرقم الأكاديمي أو البريد فارغاً
        """
        if not academic_id:
            raise ValueError('يجب تحديد الرقم الأكاديمي')
        if not email:
            raise ValueError('يجب تحديد البريد الإلكتروني')
        
        email = self.normalize_email(email)
        user = self.model(
            academic_id=academic_id,
            email=email,
            full_name=full_name,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        
        logger.info(f"تم إنشاء مستخدم جديد: {academic_id}")
        return user
    
    def create_superuser(
        self,
        academic_id: str,
        email: str,
        full_name: str,
        password: Optional[str] = None,
        **extra_fields
    ) -> 'User':
        """
        إنشاء مستخدم مدير (Superuser).
        
        Args:
            academic_id: الرقم الأكاديمي/الوظيفي
            email: البريد الإلكتروني
            full_name: الاسم الكامل
            password: كلمة المرور
            **extra_fields: حقول إضافية
            
        Returns:
            كائن المستخدم المدير المُنشأ
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('account_status', 'Active')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('المدير يجب أن يكون is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('المدير يجب أن يكون is_superuser=True')
        
        return self.create_user(academic_id, email, full_name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    جدول المستخدمين الرئيسي (نموذج مخصص).
    
    يخزن بيانات جميع مستخدمي النظام (طلاب، مدرسون، مديرون).
    يستخدم الرقم الأكاديمي بدلاً من اسم المستخدم لتسجيل الدخول.
    
    Attributes:
        academic_id: الرقم الأكاديمي/الوظيفي (فريد)
        full_name: الاسم الكامل
        email: البريد الإلكتروني (فريد)
        role: دور المستخدم
        major: التخصص (للطلاب)
        level: المستوى الدراسي (للطلاب)
        account_status: حالة الحساب
        profile_image: الصورة الشخصية
    """
    
    ACCOUNT_STATUS_CHOICES = [
        ('Inactive', 'غير مفعّل'),
        ('Active', 'مفعّل'),
        ('Suspended', 'موقوف'),
    ]
    
    # حقل تسجيل الدخول الرئيسي
    academic_id = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="الرقم الأكاديمي/الوظيفي",
        validators=[
            RegexValidator(
                regex=r'^\d{6,20}$',
                message="الرقم الأكاديمي يجب أن يكون أرقاماً فقط (6-20 رقم)"
            )
        ],
        help_text="الرقم الأكاديمي للطالب أو الرقم الوظيفي للموظف"
    )
    
    full_name = models.CharField(
        max_length=150,
        verbose_name="الاسم الكامل"
    )
    
    email = models.EmailField(
        unique=True,
        verbose_name="البريد الإلكتروني"
    )
    
    # العلاقات
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name='users',
        verbose_name="الدور",
        null=True,
        blank=True
    )
    
    major = models.ForeignKey(
        Major,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name="التخصص"
    )
    
    level = models.ForeignKey(
        Level,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name="المستوى"
    )
    
    # حقول الحالة
    account_status = models.CharField(
        max_length=20,
        choices=ACCOUNT_STATUS_CHOICES,
        default='Inactive',
        verbose_name="حالة الحساب"
    )
    
    profile_image = models.ImageField(
        upload_to='profiles/%Y/%m/',
        blank=True,
        null=True,
        verbose_name="الصورة الشخصية"
    )
    
    # حقول Django الأساسية
    is_staff = models.BooleanField(
        default=False,
        verbose_name="موظف",
        help_text="يحدد إمكانية الوصول للوحة التحكم"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط",
        help_text="يحدد إمكانية تسجيل الدخول"
    )
    
    # الحذف الناعم
    is_deleted = models.BooleanField(
        default=False,
        verbose_name="محذوف",
        help_text="حذف ناعم (Soft Delete)"
    )
    
    # التواريخ
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ آخر تحديث"
    )
    
    last_login_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="آخر IP لتسجيل الدخول"
    )
    
    # إعدادات المستخدم
    objects = UserManager()
    
    USERNAME_FIELD = 'academic_id'
    REQUIRED_FIELDS = ['email', 'full_name']
    
    class Meta:
        db_table = 'users'
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمون"
        indexes = [
            models.Index(fields=['academic_id', 'account_status'], name='idx_user_academic_status'),
            models.Index(fields=['role', 'is_deleted'], name='idx_user_role_deleted'),
            models.Index(fields=['major', 'level'], name='idx_user_major_level'),
            models.Index(fields=['email'], name='idx_user_email'),
        ]
    
    def __str__(self) -> str:
        return f"{self.full_name} ({self.academic_id})"
    
    def has_permission(self, permission_name: str) -> bool:
        """
        التحقق من امتلاك المستخدم لصلاحية معينة.
        
        Args:
            permission_name: اسم الصلاحية (مثل: 'can_upload_file')
            
        Returns:
            True إذا كان يمتلك الصلاحية، False بخلاف ذلك
            
        Example:
            >>> if user.has_permission('can_upload_file'):
            ...     # السماح برفع الملف
        """
        if self.is_superuser:
            return True
        
        if not self.role:
            return False
        
        return self.role.role_permissions.filter(
            permission__permission_name=permission_name
        ).exists()
    
    def get_permissions_list(self) -> List[str]:
        """
        الحصول على قائمة بجميع صلاحيات المستخدم.
        
        Returns:
            قائمة بأسماء الصلاحيات
        """
        if self.is_superuser:
            return list(Permission.objects.values_list('permission_name', flat=True))
        
        if not self.role:
            return []
        
        return list(
            self.role.role_permissions.values_list(
                'permission__permission_name',
                flat=True
            )
        )
    
    def get_role_name(self) -> str:
        """
        الحصول على اسم دور المستخدم.
        
        Returns:
            اسم الدور أو 'غير محدد'
        """
        return self.role.role_name if self.role else 'غير محدد'
    
    def soft_delete(self) -> None:
        """
        حذف ناعم للمستخدم.
        
        يُعطّل الحساب بدلاً من حذفه نهائياً.
        """
        self.is_deleted = True
        self.is_active = False
        self.account_status = 'Inactive'
        self.save(update_fields=['is_deleted', 'is_active', 'account_status', 'updated_at'])
        logger.info(f"تم حذف المستخدم (ناعم): {self.academic_id}")


class VerificationCode(models.Model):
    """
    جدول رموز التحقق (OTP) لتفعيل الحسابات.
    
    يخزن رموز مؤقتة يتم إرسالها عبر البريد الإلكتروني.
    
    Attributes:
        user: المستخدم المرتبط
        verification_code: رمز التحقق
        code_type: نوع الرمز
        expires_at: وقت انتهاء الصلاحية
        is_used: هل تم استخدام الرمز؟
    """
    
    CODE_TYPE_CHOICES = [
        ('email_verification', 'تحقق البريد الإلكتروني'),
        ('password_reset', 'إعادة تعيين كلمة المرور'),
        ('two_factor', 'التحقق الثنائي'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='verification_codes',
        verbose_name="المستخدم"
    )
    
    verification_code = models.CharField(
        max_length=10,
        verbose_name="رمز التحقق"
    )
    
    code_type = models.CharField(
        max_length=30,
        choices=CODE_TYPE_CHOICES,
        default='email_verification',
        verbose_name="نوع الرمز"
    )
    
    expires_at = models.DateTimeField(
        verbose_name="تاريخ انتهاء الصلاحية"
    )
    
    is_used = models.BooleanField(
        default=False,
        verbose_name="تم الاستخدام"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    class Meta:
        db_table = 'verification_codes'
        verbose_name = "رمز تحقق"
        verbose_name_plural = "رموز التحقق"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'code_type', 'is_used'], name='idx_verification_user_type'),
            models.Index(fields=['verification_code', 'expires_at'], name='idx_verification_code_exp'),
        ]
    
    def __str__(self) -> str:
        return f"{self.user.academic_id} - {self.get_code_type_display()}"
    
    def is_valid(self) -> bool:
        """
        التحقق من صلاحية الرمز.
        
        Returns:
            True إذا كان الرمز صالحاً وغير مستخدم
        """
        return not self.is_used and timezone.now() < self.expires_at
    
    def mark_as_used(self) -> None:
        """وضع علامة 'تم الاستخدام' على الرمز."""
        self.is_used = True
        self.save(update_fields=['is_used'])


class PasswordResetToken(models.Model):
    """
    جدول رموز إعادة تعيين كلمة المرور.
    
    يخزن رموز طويلة وآمنة لإعادة تعيين كلمة المرور.
    
    Attributes:
        user: المستخدم المرتبط
        reset_token: الرمز السري
        expires_at: وقت انتهاء الصلاحية
        is_used: هل تم استخدام الرمز؟
    """
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='password_reset_tokens',
        verbose_name="المستخدم"
    )
    
    reset_token = models.CharField(
        max_length=255,
        unique=True,
        verbose_name="رمز إعادة التعيين"
    )
    
    expires_at = models.DateTimeField(
        verbose_name="تاريخ انتهاء الصلاحية"
    )
    
    is_used = models.BooleanField(
        default=False,
        verbose_name="تم الاستخدام"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    
    class Meta:
        db_table = 'password_reset_tokens'
        verbose_name = "رمز إعادة تعيين كلمة المرور"
        verbose_name_plural = "رموز إعادة تعيين كلمة المرور"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['reset_token', 'is_used'], name='idx_reset_token_used'),
            models.Index(fields=['user', 'expires_at'], name='idx_reset_user_exp'),
        ]
    
    def __str__(self) -> str:
        return f"{self.user.academic_id} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    def is_valid(self) -> bool:
        """
        التحقق من صلاحية الرمز.
        
        Returns:
            True إذا كان الرمز صالحاً وغير مستخدم
        """
        return not self.is_used and timezone.now() < self.expires_at
    
    def mark_as_used(self) -> None:
        """وضع علامة 'تم الاستخدام' على الرمز."""
        self.is_used = True
        self.save(update_fields=['is_used'])
