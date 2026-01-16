"""
الأدوات المساعدة لمشروع S-ACM.
Utility Functions

يحتوي هذا الملف على دوال مساعدة متنوعة.
"""

import hashlib
import os
import secrets
import string
from datetime import datetime
from typing import Optional, Any


def generate_random_string(length: int = 32, include_special: bool = False) -> str:
    """
    توليد سلسلة عشوائية.
    
    Args:
        length: طول السلسلة
        include_special: تضمين رموز خاصة؟
        
    Returns:
        سلسلة عشوائية
    """
    chars = string.ascii_letters + string.digits
    if include_special:
        chars += string.punctuation
    return ''.join(secrets.choice(chars) for _ in range(length))


def generate_otp(length: int = 6) -> str:
    """
    توليد رمز OTP رقمي.
    
    Args:
        length: طول الرمز
        
    Returns:
        رمز رقمي
    """
    return ''.join(secrets.choice(string.digits) for _ in range(length))


def hash_string(text: str, algorithm: str = 'sha256') -> str:
    """
    تشفير نص باستخدام خوارزمية هاش.
    
    Args:
        text: النص
        algorithm: الخوارزمية
        
    Returns:
        النص المشفر
    """
    hasher = hashlib.new(algorithm)
    hasher.update(text.encode('utf-8'))
    return hasher.hexdigest()


def format_file_size(size_bytes: int) -> str:
    """
    تنسيق حجم الملف بشكل قابل للقراءة.
    
    Args:
        size_bytes: الحجم بالبايت
        
    Returns:
        الحجم المنسق (مثال: "2.5 MB")
    """
    if not size_bytes:
        return "0 B"
    
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def get_file_extension(filename: str) -> str:
    """
    الحصول على امتداد الملف.
    
    Args:
        filename: اسم الملف
        
    Returns:
        الامتداد (مثال: ".pdf")
    """
    _, ext = os.path.splitext(filename)
    return ext.lower()


def sanitize_filename(filename: str) -> str:
    """
    تنظيف اسم الملف من الأحرف غير المسموحة.
    
    Args:
        filename: اسم الملف الأصلي
        
    Returns:
        اسم الملف المُنظّف
    """
    # إزالة الأحرف غير المسموحة
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # إزالة المسافات المتكررة
    while '  ' in filename:
        filename = filename.replace('  ', ' ')
    
    return filename.strip()


def truncate_text(text: str, max_length: int = 100, suffix: str = '...') -> str:
    """
    اقتطاع النص إذا تجاوز الحد.
    
    Args:
        text: النص
        max_length: الحد الأقصى
        suffix: اللاحقة
        
    Returns:
        النص المقتطع
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)].strip() + suffix


def format_datetime(dt: datetime, format_str: str = '%Y-%m-%d %H:%M') -> str:
    """
    تنسيق التاريخ والوقت.
    
    Args:
        dt: كائن التاريخ
        format_str: صيغة التنسيق
        
    Returns:
        التاريخ المنسق
    """
    if not dt:
        return ''
    return dt.strftime(format_str)


def format_datetime_arabic(dt: datetime) -> str:
    """
    تنسيق التاريخ والوقت بالعربية.
    
    Args:
        dt: كائن التاريخ
        
    Returns:
        التاريخ المنسق بالعربية
    """
    if not dt:
        return ''
    
    arabic_months = [
        'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
        'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
    ]
    
    month = arabic_months[dt.month - 1]
    return f"{dt.day} {month} {dt.year}"


def time_since(dt: datetime) -> str:
    """
    الحصول على الوقت المنقضي منذ تاريخ معين.
    
    Args:
        dt: كائن التاريخ
        
    Returns:
        الوقت المنقضي (مثال: "منذ 5 دقائق")
    """
    from django.utils import timezone
    
    if not dt:
        return ''
    
    now = timezone.now()
    diff = now - dt
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return 'الآن'
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f'منذ {minutes} دقيقة' if minutes == 1 else f'منذ {minutes} دقائق'
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f'منذ {hours} ساعة' if hours == 1 else f'منذ {hours} ساعات'
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f'منذ {days} يوم' if days == 1 else f'منذ {days} أيام'
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f'منذ {weeks} أسبوع' if weeks == 1 else f'منذ {weeks} أسابيع'
    else:
        return format_datetime_arabic(dt)


def safe_int(value: Any, default: int = 0) -> int:
    """
    تحويل آمن إلى عدد صحيح.
    
    Args:
        value: القيمة
        default: القيمة الافتراضية
        
    Returns:
        العدد الصحيح
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    """
    تحويل آمن إلى عدد عشري.
    
    Args:
        value: القيمة
        default: القيمة الافتراضية
        
    Returns:
        العدد العشري
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def is_valid_email(email: str) -> bool:
    """
    التحقق من صحة البريد الإلكتروني.
    
    Args:
        email: البريد الإلكتروني
        
    Returns:
        True إذا كان صالحاً
    """
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def mask_email(email: str) -> str:
    """
    إخفاء جزء من البريد الإلكتروني.
    
    Args:
        email: البريد الإلكتروني
        
    Returns:
        البريد المخفي (مثال: "u***@gmail.com")
    """
    if '@' not in email:
        return email
    
    local, domain = email.split('@')
    if len(local) <= 2:
        masked_local = local[0] + '***'
    else:
        masked_local = local[0] + '***' + local[-1]
    
    return f"{masked_local}@{domain}"
