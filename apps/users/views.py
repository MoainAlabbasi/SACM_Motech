"""
Views لتطبيق المستخدمين.
Users Views

يحتوي على views المصادقة والملف الشخصي.
"""

import logging

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods

from .services import AuthService, UserService
from core.decorators import get_client_ip

logger = logging.getLogger(__name__)


def home_view(request):
    """الصفحة الرئيسية."""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    return render(request, 'users/home.html')


@require_http_methods(["GET", "POST"])
def login_view(request):
    """صفحة تسجيل الدخول."""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        academic_id = request.POST.get('academic_id', '').strip()
        password = request.POST.get('password', '')
        
        if not academic_id or not password:
            messages.error(request, 'يرجى إدخال الرقم الأكاديمي وكلمة المرور')
            return render(request, 'users/login.html')
        
        user, message = AuthService.login(
            academic_id=academic_id,
            password=password,
            ip_address=get_client_ip(request)
        )
        
        if user:
            login(request, user)
            messages.success(request, f'مرحباً {user.full_name}')
            
            # إعادة التوجيه للصفحة المطلوبة أو لوحة التحكم
            next_url = request.GET.get('next', 'users:dashboard')
            return redirect(next_url)
        else:
            messages.error(request, message)
    
    return render(request, 'users/login.html')


@login_required
def logout_view(request):
    """تسجيل الخروج."""
    logout(request)
    messages.success(request, 'تم تسجيل الخروج بنجاح')
    return redirect('users:home')


@require_http_methods(["GET", "POST"])
def register_view(request):
    """صفحة التسجيل."""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    
    # الحصول على التخصصات والمستويات للنموذج
    from .models import Major, Level
    majors = Major.objects.filter(is_active=True)
    levels = Level.objects.filter(is_active=True)
    
    if request.method == 'POST':
        academic_id = request.POST.get('academic_id', '').strip()
        email = request.POST.get('email', '').strip()
        full_name = request.POST.get('full_name', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        major_id = request.POST.get('major')
        level_id = request.POST.get('level')
        
        # التحقق من البيانات
        if not all([academic_id, email, full_name, password]):
            messages.error(request, 'يرجى ملء جميع الحقول المطلوبة')
            return render(request, 'users/register.html', {
                'majors': majors,
                'levels': levels
            })
        
        if password != password_confirm:
            messages.error(request, 'كلمتا المرور غير متطابقتين')
            return render(request, 'users/register.html', {
                'majors': majors,
                'levels': levels
            })
        
        if len(password) < 8:
            messages.error(request, 'كلمة المرور يجب أن تكون 8 أحرف على الأقل')
            return render(request, 'users/register.html', {
                'majors': majors,
                'levels': levels
            })
        
        user, message = AuthService.register_user(
            academic_id=academic_id,
            email=email,
            full_name=full_name,
            password=password,
            major_id=major_id if major_id else None,
            level_id=level_id if level_id else None
        )
        
        if user:
            messages.success(request, message)
            return redirect('users:verify_email')
        else:
            messages.error(request, message)
    
    return render(request, 'users/register.html', {
        'majors': majors,
        'levels': levels
    })


@require_http_methods(["GET", "POST"])
def verify_email_view(request):
    """صفحة التحقق من البريد الإلكتروني."""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        academic_id = request.POST.get('academic_id', '').strip()
        code = request.POST.get('code', '').strip()
        
        if not academic_id or not code:
            messages.error(request, 'يرجى إدخال الرقم الأكاديمي ورمز التحقق')
            return render(request, 'users/verify_email.html')
        
        success, message = AuthService.verify_email(academic_id, code)
        
        if success:
            messages.success(request, message)
            return redirect('users:login')
        else:
            messages.error(request, message)
    
    return render(request, 'users/verify_email.html')


@require_http_methods(["GET", "POST"])
def forgot_password_view(request):
    """صفحة نسيت كلمة المرور."""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        
        if not email:
            messages.error(request, 'يرجى إدخال البريد الإلكتروني')
            return render(request, 'users/forgot_password.html')
        
        success, message = AuthService.request_password_reset(email)
        messages.success(request, message)
        return redirect('users:login')
    
    return render(request, 'users/forgot_password.html')


@require_http_methods(["GET", "POST"])
def reset_password_view(request, token):
    """صفحة إعادة تعيين كلمة المرور."""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        
        if not password:
            messages.error(request, 'يرجى إدخال كلمة المرور الجديدة')
            return render(request, 'users/reset_password.html', {'token': token})
        
        if password != password_confirm:
            messages.error(request, 'كلمتا المرور غير متطابقتين')
            return render(request, 'users/reset_password.html', {'token': token})
        
        if len(password) < 8:
            messages.error(request, 'كلمة المرور يجب أن تكون 8 أحرف على الأقل')
            return render(request, 'users/reset_password.html', {'token': token})
        
        success, message = AuthService.reset_password(token, password)
        
        if success:
            messages.success(request, message)
            return redirect('users:login')
        else:
            messages.error(request, message)
    
    return render(request, 'users/reset_password.html', {'token': token})


@login_required
def dashboard_view(request):
    """لوحة التحكم الرئيسية."""
    user = request.user
    context = {
        'user': user,
    }
    
    # إحصائيات حسب الدور
    if user.role:
        role_name = user.role.role_name
        
        if role_name == 'Student':
            # إحصائيات الطالب
            from apps.content.models import LectureFile
            from apps.notifications.services import NotificationService
            
            context['recent_files'] = LectureFile.objects.filter(
                course__major=user.major,
                course__level=user.level,
                is_active=True,
                is_visible=True
            ).select_related('course', 'uploader')[:5]
            
            context['unread_notifications'] = NotificationService.get_unread_count(user)
        
        elif role_name == 'Instructor':
            # إحصائيات المدرس
            from apps.courses.models import InstructorCourse
            from apps.content.models import LectureFile
            
            context['my_courses'] = InstructorCourse.objects.filter(
                user=user,
                is_active=True
            ).select_related('course')[:5]
            
            context['my_files_count'] = LectureFile.objects.filter(
                uploader=user,
                is_active=True
            ).count()
        
        elif role_name == 'Admin':
            # إحصائيات المدير
            from apps.users.models import User
            from apps.courses.models import Course
            from apps.content.models import LectureFile
            
            context['total_users'] = User.objects.filter(is_deleted=False).count()
            context['total_courses'] = Course.objects.filter(is_active=True).count()
            context['total_files'] = LectureFile.objects.filter(is_active=True).count()
    
    return render(request, 'users/dashboard.html', context)


@login_required
def profile_view(request):
    """صفحة الملف الشخصي."""
    return render(request, 'users/profile.html', {'user': request.user})


@login_required
@require_http_methods(["GET", "POST"])
def edit_profile_view(request):
    """صفحة تعديل الملف الشخصي."""
    user = request.user
    
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        profile_image = request.FILES.get('profile_image')
        
        kwargs = {}
        if full_name:
            kwargs['full_name'] = full_name
        if profile_image:
            kwargs['profile_image'] = profile_image
        
        if kwargs:
            success, message = UserService.update_user_profile(user, **kwargs)
            if success:
                messages.success(request, message)
            else:
                messages.error(request, message)
        
        return redirect('users:profile')
    
    return render(request, 'users/edit_profile.html', {'user': user})


@login_required
@require_http_methods(["GET", "POST"])
def change_password_view(request):
    """صفحة تغيير كلمة المرور."""
    if request.method == 'POST':
        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        if not all([current_password, new_password, confirm_password]):
            messages.error(request, 'يرجى ملء جميع الحقول')
            return render(request, 'users/change_password.html')
        
        if not request.user.check_password(current_password):
            messages.error(request, 'كلمة المرور الحالية غير صحيحة')
            return render(request, 'users/change_password.html')
        
        if new_password != confirm_password:
            messages.error(request, 'كلمتا المرور الجديدتان غير متطابقتين')
            return render(request, 'users/change_password.html')
        
        if len(new_password) < 8:
            messages.error(request, 'كلمة المرور يجب أن تكون 8 أحرف على الأقل')
            return render(request, 'users/change_password.html')
        
        request.user.set_password(new_password)
        request.user.save()
        
        # تسجيل النشاط
        from apps.notifications.models import UserActivity
        UserActivity.log(
            user=request.user,
            activity_type='Password_Change',
            description='تم تغيير كلمة المرور'
        )
        
        messages.success(request, 'تم تغيير كلمة المرور بنجاح. يرجى تسجيل الدخول مرة أخرى.')
        logout(request)
        return redirect('users:login')
    
    return render(request, 'users/change_password.html')
