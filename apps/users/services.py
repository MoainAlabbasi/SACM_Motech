"""
خدمات إدارة المستخدمين والمصادقة لمشروع S-ACM.
User Management and Authentication Services

يحتوي هذا الملف على الخدمات التالية:
- AuthService: خدمات المصادقة والتحقق
- PermissionService: خدمات إدارة الصلاحيات
- UserService: خدمات إدارة المستخدمين
"""

import logging
import secrets
import string
from datetime import timedelta
from typing import Optional, Tuple, List, Dict, Any

from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import User, Role, Permission, VerificationCode, PasswordResetToken

logger = logging.getLogger(__name__)


class AuthService:
    """
    خدمات المصادقة والتحقق.
    
    توفر وظائف تسجيل الدخول، التسجيل، التحقق من البريد،
    وإعادة تعيين كلمة المرور.
    """
    
    @staticmethod
    def generate_verification_code(length: int = 6) -> str:
        """
        توليد رمز تحقق عشوائي.
        
        Args:
            length: طول الرمز (افتراضي: 6)
            
        Returns:
            رمز تحقق رقمي
        """
        return ''.join(secrets.choice(string.digits) for _ in range(length))
    
    @staticmethod
    def generate_reset_token(length: int = 64) -> str:
        """
        توليد رمز إعادة تعيين كلمة المرور.
        
        Args:
            length: طول الرمز (افتراضي: 64)
            
        Returns:
            رمز آمن
        """
        return secrets.token_urlsafe(length)
    
    @classmethod
    @transaction.atomic
    def register_user(
        cls,
        academic_id: str,
        email: str,
        full_name: str,
        password: str,
        role_name: str = 'Student',
        major_id: Optional[int] = None,
        level_id: Optional[int] = None
    ) -> Tuple[Optional[User], str]:
        """
        تسجيل مستخدم جديد.
        
        Args:
            academic_id: الرقم الأكاديمي
            email: البريد الإلكتروني
            full_name: الاسم الكامل
            password: كلمة المرور
            role_name: اسم الدور (افتراضي: Student)
            major_id: معرف التخصص (اختياري)
            level_id: معرف المستوى (اختياري)
            
        Returns:
            Tuple[User أو None, رسالة النتيجة]
        """
        # التحقق من عدم وجود المستخدم
        if User.objects.filter(academic_id=academic_id).exists():
            return None, "الرقم الأكاديمي مسجل مسبقاً"
        
        if User.objects.filter(email=email).exists():
            return None, "البريد الإلكتروني مسجل مسبقاً"
        
        # الحصول على الدور
        try:
            role = Role.objects.get(role_name=role_name, is_active=True)
        except Role.DoesNotExist:
            return None, f"الدور '{role_name}' غير موجود"
        
        # إنشاء المستخدم
        user = User.objects.create_user(
            academic_id=academic_id,
            email=email,
            full_name=full_name,
            password=password,
            role=role,
            major_id=major_id,
            level_id=level_id,
            account_status='Inactive'
        )
        
        # إنشاء رمز التحقق
        verification_code = cls.generate_verification_code()
        VerificationCode.objects.create(
            user=user,
            verification_code=verification_code,
            code_type='email_verification',
            expires_at=timezone.now() + timedelta(hours=24)
        )
        
        # إرسال البريد الإلكتروني
        cls._send_verification_email(user, verification_code)
        
        logger.info(f"تم تسجيل مستخدم جديد: {academic_id}")
        return user, "تم التسجيل بنجاح. يرجى التحقق من بريدك الإلكتروني."
    
    @classmethod
    def verify_email(cls, academic_id: str, code: str) -> Tuple[bool, str]:
        """
        التحقق من البريد الإلكتروني.
        
        Args:
            academic_id: الرقم الأكاديمي
            code: رمز التحقق
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        try:
            user = User.objects.get(academic_id=academic_id)
        except User.DoesNotExist:
            return False, "المستخدم غير موجود"
        
        if user.account_status == 'Active':
            return False, "الحساب مفعّل مسبقاً"
        
        verification = VerificationCode.objects.filter(
            user=user,
            verification_code=code,
            code_type='email_verification',
            is_used=False
        ).first()
        
        if not verification:
            return False, "رمز التحقق غير صحيح"
        
        if not verification.is_valid():
            return False, "انتهت صلاحية رمز التحقق"
        
        # تفعيل الحساب
        verification.mark_as_used()
        user.account_status = 'Active'
        user.save(update_fields=['account_status', 'updated_at'])
        
        logger.info(f"تم تفعيل حساب: {academic_id}")
        return True, "تم تفعيل الحساب بنجاح"
    
    @classmethod
    def login(
        cls,
        academic_id: str,
        password: str,
        ip_address: Optional[str] = None
    ) -> Tuple[Optional[User], str]:
        """
        تسجيل الدخول.
        
        Args:
            academic_id: الرقم الأكاديمي
            password: كلمة المرور
            ip_address: عنوان IP (اختياري)
            
        Returns:
            Tuple[User أو None, رسالة النتيجة]
        """
        user = authenticate(username=academic_id, password=password)
        
        if not user:
            logger.warning(f"محاولة دخول فاشلة: {academic_id}")
            return None, "الرقم الأكاديمي أو كلمة المرور غير صحيحة"
        
        if user.is_deleted:
            return None, "الحساب محذوف"
        
        if user.account_status == 'Inactive':
            return None, "الحساب غير مفعّل. يرجى التحقق من بريدك الإلكتروني."
        
        if user.account_status == 'Suspended':
            return None, "الحساب موقوف. يرجى التواصل مع الإدارة."
        
        # تحديث معلومات الدخول
        if ip_address:
            user.last_login_ip = ip_address
        user.last_login = timezone.now()
        user.save(update_fields=['last_login', 'last_login_ip', 'updated_at'])
        
        logger.info(f"تسجيل دخول ناجح: {academic_id}")
        return user, "تم تسجيل الدخول بنجاح"
    
    @classmethod
    @transaction.atomic
    def request_password_reset(cls, email: str) -> Tuple[bool, str]:
        """
        طلب إعادة تعيين كلمة المرور.
        
        Args:
            email: البريد الإلكتروني
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        try:
            user = User.objects.get(email=email, is_deleted=False)
        except User.DoesNotExist:
            # لا نكشف عن وجود البريد لأسباب أمنية
            return True, "إذا كان البريد مسجلاً، ستصلك رسالة إعادة التعيين."
        
        # إلغاء الرموز السابقة
        PasswordResetToken.objects.filter(
            user=user,
            is_used=False
        ).update(is_used=True)
        
        # إنشاء رمز جديد
        reset_token = cls.generate_reset_token()
        PasswordResetToken.objects.create(
            user=user,
            reset_token=reset_token,
            expires_at=timezone.now() + timedelta(hours=1)
        )
        
        # إرسال البريد
        cls._send_password_reset_email(user, reset_token)
        
        logger.info(f"طلب إعادة تعيين كلمة المرور: {email}")
        return True, "إذا كان البريد مسجلاً، ستصلك رسالة إعادة التعيين."
    
    @classmethod
    @transaction.atomic
    def reset_password(
        cls,
        reset_token: str,
        new_password: str
    ) -> Tuple[bool, str]:
        """
        إعادة تعيين كلمة المرور.
        
        Args:
            reset_token: رمز إعادة التعيين
            new_password: كلمة المرور الجديدة
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        try:
            token = PasswordResetToken.objects.get(
                reset_token=reset_token,
                is_used=False
            )
        except PasswordResetToken.DoesNotExist:
            return False, "رمز إعادة التعيين غير صحيح"
        
        if not token.is_valid():
            return False, "انتهت صلاحية رمز إعادة التعيين"
        
        # تحديث كلمة المرور
        user = token.user
        user.set_password(new_password)
        user.save(update_fields=['password', 'updated_at'])
        
        # وضع علامة مستخدم على الرمز
        token.mark_as_used()
        
        logger.info(f"تم إعادة تعيين كلمة المرور: {user.academic_id}")
        return True, "تم تغيير كلمة المرور بنجاح"
    
    @staticmethod
    def _send_verification_email(user: User, code: str) -> None:
        """إرسال بريد التحقق."""
        subject = "تفعيل حسابك في نظام S-ACM"
        message = f"""
        مرحباً {user.full_name}،
        
        شكراً لتسجيلك في نظام إدارة المحتوى الأكاديمي الذكي (S-ACM).
        
        رمز التحقق الخاص بك هو: {code}
        
        هذا الرمز صالح لمدة 24 ساعة.
        
        مع تحيات،
        فريق S-ACM
        """
        
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False
            )
            logger.info(f"تم إرسال بريد التحقق إلى: {user.email}")
        except Exception as e:
            logger.error(f"فشل إرسال بريد التحقق: {e}")
    
    @staticmethod
    def _send_password_reset_email(user: User, token: str) -> None:
        """إرسال بريد إعادة تعيين كلمة المرور."""
        subject = "إعادة تعيين كلمة المرور - S-ACM"
        reset_url = f"http://localhost:8000/reset-password/{token}/"
        message = f"""
        مرحباً {user.full_name}،
        
        تلقينا طلباً لإعادة تعيين كلمة المرور الخاصة بحسابك.
        
        لإعادة تعيين كلمة المرور، انقر على الرابط التالي:
        {reset_url}
        
        هذا الرابط صالح لمدة ساعة واحدة فقط.
        
        إذا لم تطلب إعادة تعيين كلمة المرور، يمكنك تجاهل هذه الرسالة.
        
        مع تحيات،
        فريق S-ACM
        """
        
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False
            )
            logger.info(f"تم إرسال بريد إعادة التعيين إلى: {user.email}")
        except Exception as e:
            logger.error(f"فشل إرسال بريد إعادة التعيين: {e}")


class PermissionService:
    """
    خدمات إدارة الصلاحيات.
    
    توفر وظائف التحقق من الصلاحيات وإدارتها.
    """
    
    @staticmethod
    def check_permission(user: User, permission_name: str) -> bool:
        """
        التحقق من امتلاك المستخدم لصلاحية معينة.
        
        Args:
            user: كائن المستخدم
            permission_name: اسم الصلاحية
            
        Returns:
            True إذا كان يمتلك الصلاحية
        """
        return user.has_permission(permission_name)
    
    @staticmethod
    def get_user_permissions(user: User) -> List[str]:
        """
        الحصول على جميع صلاحيات المستخدم.
        
        Args:
            user: كائن المستخدم
            
        Returns:
            قائمة بأسماء الصلاحيات
        """
        return user.get_permissions_list()
    
    @staticmethod
    def get_role_permissions(role: Role) -> List[Dict[str, Any]]:
        """
        الحصول على صلاحيات دور معين.
        
        Args:
            role: كائن الدور
            
        Returns:
            قائمة بالصلاحيات مع تفاصيلها
        """
        return list(
            Permission.objects.filter(
                role_permissions__role=role
            ).values('id', 'permission_name', 'description', 'category')
        )
    
    @classmethod
    @transaction.atomic
    def assign_permission_to_role(
        cls,
        role_id: int,
        permission_name: str
    ) -> Tuple[bool, str]:
        """
        إسناد صلاحية لدور.
        
        Args:
            role_id: معرف الدور
            permission_name: اسم الصلاحية
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        from .models import RolePermission
        
        try:
            role = Role.objects.get(id=role_id)
            permission = Permission.objects.get(permission_name=permission_name)
        except (Role.DoesNotExist, Permission.DoesNotExist) as e:
            return False, str(e)
        
        _, created = RolePermission.objects.get_or_create(
            role=role,
            permission=permission
        )
        
        if created:
            logger.info(f"تم إسناد صلاحية {permission_name} للدور {role.role_name}")
            return True, "تم إسناد الصلاحية بنجاح"
        return False, "الصلاحية مُسندة مسبقاً"
    
    @classmethod
    @transaction.atomic
    def revoke_permission_from_role(
        cls,
        role_id: int,
        permission_name: str
    ) -> Tuple[bool, str]:
        """
        إلغاء صلاحية من دور.
        
        Args:
            role_id: معرف الدور
            permission_name: اسم الصلاحية
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        from .models import RolePermission
        
        deleted, _ = RolePermission.objects.filter(
            role_id=role_id,
            permission__permission_name=permission_name
        ).delete()
        
        if deleted:
            logger.info(f"تم إلغاء صلاحية {permission_name} من الدور {role_id}")
            return True, "تم إلغاء الصلاحية بنجاح"
        return False, "الصلاحية غير مُسندة أصلاً"


class UserService:
    """
    خدمات إدارة المستخدمين.
    
    توفر وظائف البحث والتعديل على المستخدمين.
    """
    
    @staticmethod
    def get_user_by_academic_id(academic_id: str) -> Optional[User]:
        """
        الحصول على مستخدم بالرقم الأكاديمي.
        
        Args:
            academic_id: الرقم الأكاديمي
            
        Returns:
            كائن المستخدم أو None
        """
        try:
            return User.objects.select_related(
                'role', 'major', 'level'
            ).get(academic_id=academic_id, is_deleted=False)
        except User.DoesNotExist:
            return None
    
    @staticmethod
    def get_users_by_role(role_name: str) -> List[User]:
        """
        الحصول على مستخدمين حسب الدور.
        
        Args:
            role_name: اسم الدور
            
        Returns:
            قائمة المستخدمين
        """
        return list(
            User.objects.filter(
                role__role_name=role_name,
                is_deleted=False,
                account_status='Active'
            ).select_related('role', 'major', 'level')
        )
    
    @staticmethod
    def get_students_by_major_level(
        major_id: int,
        level_id: int
    ) -> List[User]:
        """
        الحصول على طلاب تخصص ومستوى معين.
        
        Args:
            major_id: معرف التخصص
            level_id: معرف المستوى
            
        Returns:
            قائمة الطلاب
        """
        return list(
            User.objects.filter(
                major_id=major_id,
                level_id=level_id,
                role__role_name='Student',
                is_deleted=False,
                account_status='Active'
            ).select_related('role', 'major', 'level')
        )
    
    @classmethod
    @transaction.atomic
    def update_user_profile(
        cls,
        user: User,
        **kwargs
    ) -> Tuple[bool, str]:
        """
        تحديث الملف الشخصي للمستخدم.
        
        Args:
            user: كائن المستخدم
            **kwargs: الحقول المراد تحديثها
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        allowed_fields = ['full_name', 'profile_image']
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                setattr(user, field, value)
        
        user.save()
        logger.info(f"تم تحديث الملف الشخصي: {user.academic_id}")
        return True, "تم تحديث الملف الشخصي بنجاح"
    
    @classmethod
    @transaction.atomic
    def change_user_status(
        cls,
        user_id: int,
        new_status: str,
        admin_user: User
    ) -> Tuple[bool, str]:
        """
        تغيير حالة حساب مستخدم.
        
        Args:
            user_id: معرف المستخدم
            new_status: الحالة الجديدة
            admin_user: المدير الذي يقوم بالتغيير
            
        Returns:
            Tuple[نجاح/فشل, رسالة النتيجة]
        """
        if new_status not in ['Active', 'Inactive', 'Suspended']:
            return False, "حالة غير صالحة"
        
        try:
            user = User.objects.get(id=user_id, is_deleted=False)
        except User.DoesNotExist:
            return False, "المستخدم غير موجود"
        
        old_status = user.account_status
        user.account_status = new_status
        user.save(update_fields=['account_status', 'updated_at'])
        
        logger.info(
            f"تم تغيير حالة {user.academic_id} من {old_status} إلى {new_status} "
            f"بواسطة {admin_user.academic_id}"
        )
        return True, f"تم تغيير الحالة إلى {new_status}"
