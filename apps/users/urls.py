"""
مسارات URL لتطبيق المستخدمين.
Users URL Configuration
"""

from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # الصفحة الرئيسية
    path('', views.home_view, name='home'),
    
    # المصادقة
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('verify-email/', views.verify_email_view, name='verify_email'),
    
    # إعادة تعيين كلمة المرور
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('reset-password/<str:token>/', views.reset_password_view, name='reset_password'),
    
    # لوحة التحكم
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    # الملف الشخصي
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),
    path('profile/change-password/', views.change_password_view, name='change_password'),
]
