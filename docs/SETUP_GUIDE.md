# دليل التثبيت التفصيلي لنظام S-ACM

## المتطلبات الأساسية

### 1. Python 3.11+

تحميل من: https://www.python.org/downloads/

```powershell
# التحقق من الإصدار
python --version
```

### 2. PostgreSQL 15+

تحميل من: https://www.postgresql.org/download/windows/

بعد التثبيت، تأكد من إضافة PostgreSQL إلى PATH.

### 3. Git

تحميل من: https://git-scm.com/download/win

---

## خطوات التثبيت

### الخطوة 1: استنساخ المستودع

```powershell
git clone https://github.com/MoainAlabbasi/SACM_Motech.git
cd SACM_Motech
```

### الخطوة 2: إنشاء البيئة الافتراضية

```powershell
# إنشاء البيئة
python -m venv venv

# تفعيل البيئة (PowerShell)
.\venv\Scripts\Activate.ps1

# أو (CMD)
.\venv\Scripts\activate.bat
```

### الخطوة 3: تثبيت الاعتماديات

```powershell
# للتطوير
pip install -r requirements/development.txt

# للإنتاج
pip install -r requirements/production.txt
```

### الخطوة 4: إعداد PostgreSQL

```powershell
# الدخول إلى PostgreSQL
psql -U postgres

# إنشاء قاعدة البيانات
CREATE DATABASE sacm_db;

# إنشاء المستخدم
CREATE USER sacm_user WITH PASSWORD 'your_secure_password';

# منح الصلاحيات
GRANT ALL PRIVILEGES ON DATABASE sacm_db TO sacm_user;

# الخروج
\q
```

### الخطوة 5: إعداد ملف البيئة

```powershell
# نسخ ملف البيئة
copy .env.example .env
```

افتح ملف `.env` وعدّل الإعدادات:

```env
# الإعدادات الأساسية
DEBUG=True
SECRET_KEY=your-super-secret-key-here-change-in-production
ALLOWED_HOSTS=localhost,127.0.0.1

# قاعدة البيانات
DATABASE_URL=postgres://sacm_user:your_secure_password@localhost:5432/sacm_db

# البريد الإلكتروني (للتطوير)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend

# Gemini AI (اختياري)
GEMINI_API_KEY=your-gemini-api-key
```

### الخطوة 6: تطبيق الترحيلات

```powershell
python manage.py migrate
```

### الخطوة 7: إنشاء البيانات الأولية

```powershell
# إنشاء المستخدم الإداري
python manage.py createsuperuser
```

### الخطوة 8: تشغيل الخادم

```powershell
python manage.py runserver
```

---

## إعداد البيانات الأولية

### إنشاء الأدوار والصلاحيات

يمكنك إنشاء البيانات الأولية من خلال Django Shell:

```powershell
python manage.py shell
```

```python
from apps.users.models import Role, Permission, RolePermission

# إنشاء الأدوار
admin_role = Role.objects.create(role_name='Admin', description='مدير النظام')
instructor_role = Role.objects.create(role_name='Instructor', description='مدرس')
student_role = Role.objects.create(role_name='Student', description='طالب')

# إنشاء الصلاحيات
permissions = [
    ('can_upload_file', 'رفع الملفات', 'content'),
    ('can_delete_own_file', 'حذف ملفاته', 'content'),
    ('can_delete_any_file', 'حذف أي ملف', 'content'),
    ('can_edit_own_file', 'تعديل ملفاته', 'content'),
    ('can_view_all_files', 'عرض جميع الملفات', 'content'),
    ('can_send_notification', 'إرسال الإشعارات', 'notifications'),
    ('can_delete_any_notification', 'حذف أي إشعار', 'notifications'),
    ('can_use_ai_summary', 'استخدام التلخيص الذكي', 'ai'),
    ('can_use_ai_questions', 'توليد الأسئلة', 'ai'),
    ('can_manage_users', 'إدارة المستخدمين', 'users'),
    ('can_manage_courses', 'إدارة المقررات', 'courses'),
]

for name, desc, cat in permissions:
    Permission.objects.create(permission_name=name, description=desc, category=cat)

# ربط الصلاحيات بالأدوار
# Admin - جميع الصلاحيات
for perm in Permission.objects.all():
    RolePermission.objects.create(role=admin_role, permission=perm)

# Instructor - صلاحيات محددة
instructor_perms = ['can_upload_file', 'can_delete_own_file', 'can_edit_own_file', 
                    'can_send_notification', 'can_use_ai_summary', 'can_use_ai_questions']
for perm_name in instructor_perms:
    perm = Permission.objects.get(permission_name=perm_name)
    RolePermission.objects.create(role=instructor_role, permission=perm)

# Student - صلاحيات محدودة
student_perms = ['can_use_ai_summary', 'can_use_ai_questions']
for perm_name in student_perms:
    perm = Permission.objects.get(permission_name=perm_name)
    RolePermission.objects.create(role=student_role, permission=perm)

print("تم إنشاء الأدوار والصلاحيات بنجاح!")
```

### إنشاء التخصصات والمستويات

```python
from apps.users.models import Major, Level

# التخصصات
majors = [
    ('CS', 'علوم الحاسب'),
    ('IS', 'نظم المعلومات'),
    ('IT', 'تقنية المعلومات'),
    ('SE', 'هندسة البرمجيات'),
]

for code, name in majors:
    Major.objects.create(major_code=code, major_name=name)

# المستويات
for i in range(1, 9):
    Level.objects.create(level_name=f'المستوى {i}', level_number=i)

print("تم إنشاء التخصصات والمستويات بنجاح!")
```

---

## إعداد Gemini AI (اختياري)

### 1. الحصول على API Key

1. اذهب إلى: https://makersuite.google.com/app/apikey
2. أنشئ مفتاح API جديد
3. انسخ المفتاح

### 2. إضافة المفتاح للبيئة

```env
GEMINI_API_KEY=your-api-key-here
```

### 3. اختبار الاتصال

```python
from apps.ai_engine.gemini_client import GeminiClient

client = GeminiClient()
if client.is_available():
    print("Gemini AI متصل بنجاح!")
else:
    print("فشل الاتصال بـ Gemini AI")
```

---

## استكشاف الأخطاء

### مشكلة: خطأ في الاتصال بقاعدة البيانات

```
تأكد من:
1. PostgreSQL يعمل
2. بيانات الاتصال صحيحة في .env
3. قاعدة البيانات موجودة
```

### مشكلة: خطأ في الترحيلات

```powershell
# إعادة إنشاء الترحيلات
python manage.py makemigrations
python manage.py migrate
```

### مشكلة: الملفات الثابتة لا تظهر

```powershell
python manage.py collectstatic
```

---

## الأوامر المفيدة

```powershell
# إنشاء ترحيلات جديدة
python manage.py makemigrations

# تطبيق الترحيلات
python manage.py migrate

# إنشاء مستخدم إداري
python manage.py createsuperuser

# تشغيل الخادم
python manage.py runserver

# تشغيل Shell
python manage.py shell

# جمع الملفات الثابتة
python manage.py collectstatic

# تشغيل الاختبارات
python manage.py test
```
