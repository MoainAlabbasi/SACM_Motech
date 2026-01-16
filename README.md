# نظام إدارة المحتوى الأكاديمي الذكي (S-ACM)

<div align="center">

![S-ACM Logo](https://img.shields.io/badge/S--ACM-v1.0.0-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11+-green?style=for-the-badge&logo=python)
![Django](https://img.shields.io/badge/Django-5.1-green?style=for-the-badge&logo=django)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue?style=for-the-badge&logo=postgresql)

**نظام متكامل لإدارة المحتوى التعليمي مع ذكاء اصطناعي مدمج**

</div>

---

## 📋 نظرة عامة

نظام S-ACM (Smart Academic Content Management) هو حل متكامل لإدارة المحتوى الأكاديمي، يوفر بيئة رقمية مركزية للطلاب والمدرسين والإداريين. يتميز النظام بدمج الذكاء الاصطناعي (Google Gemini) لتوليد الملخصات والأسئلة الاختبارية تلقائياً.

### المميزات الرئيسية

- 🔐 **نظام صلاحيات متقدم (RBAC)**: إدارة دقيقة للأدوار والصلاحيات
- 📚 **إدارة المقررات والملفات**: رفع، تنظيم، ومشاركة المحتوى التعليمي
- 🤖 **ذكاء اصطناعي مدمج**: توليد ملخصات وأسئلة باستخدام Gemini AI
- 🔔 **نظام إشعارات ذكي**: إشعارات فورية للطلاب والمدرسين
- 📊 **تتبع النشاط**: سجل شامل لجميع الأنشطة في النظام
- 🎨 **واجهة عربية حديثة**: تصميم RTL متجاوب مع Bootstrap 5

---

## 🏗️ البنية التقنية

### المكدس التقني (Tech Stack)

| المكون | التقنية |
|--------|---------|
| **Backend** | Django 5.1 (MVT Pattern) |
| **Database** | PostgreSQL 15+ |
| **Frontend** | Bootstrap 5 + HTMX |
| **AI Engine** | Google Gemini API |
| **Authentication** | Django Auth + Custom RBAC |

### هيكل المشروع

```
SACM_Motech/
├── apps/                    # التطبيقات
│   ├── users/              # إدارة المستخدمين والصلاحيات
│   ├── courses/            # إدارة المقررات
│   ├── content/            # إدارة المحتوى والملفات
│   ├── notifications/      # نظام الإشعارات
│   └── ai_engine/          # محرك الذكاء الاصطناعي
├── config/                  # إعدادات المشروع
│   └── settings/           # إعدادات متعددة البيئات
├── core/                    # الأدوات المشتركة
├── templates/              # قوالب HTML
├── static/                 # الملفات الثابتة
├── media/                  # ملفات المستخدمين
└── requirements/           # الاعتماديات
```

---

## 🚀 التثبيت والتشغيل

### المتطلبات الأساسية

- Python 3.11+
- PostgreSQL 15+
- Git

### خطوات التثبيت (Windows)

#### 1. استنساخ المستودع

```powershell
git clone https://github.com/MoainAlabbasi/SACM_Motech.git
cd SACM_Motech
```

#### 2. إنشاء البيئة الافتراضية

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

#### 3. تثبيت الاعتماديات

```powershell
pip install -r requirements/development.txt
```

#### 4. إعداد قاعدة البيانات

```powershell
# إنشاء قاعدة بيانات PostgreSQL
psql -U postgres -c "CREATE DATABASE sacm_db;"
psql -U postgres -c "CREATE USER sacm_user WITH PASSWORD 'your_password';"
psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE sacm_db TO sacm_user;"
```

#### 5. إعداد ملف البيئة

```powershell
# نسخ ملف البيئة
copy .env.example .env

# تعديل الإعدادات في .env
notepad .env
```

#### 6. تطبيق الترحيلات

```powershell
python manage.py migrate
```

#### 7. إنشاء المستخدم الإداري

```powershell
python manage.py createsuperuser
```

#### 8. تشغيل الخادم

```powershell
python manage.py runserver
```

الآن يمكنك الوصول للنظام على: `http://127.0.0.1:8000/`

---

## 📊 نماذج قاعدة البيانات

### الجداول الرئيسية (16 جدول)

| المجموعة | الجداول |
|----------|---------|
| **المستخدمين** | User, Role, Permission, RolePermission |
| **الأكاديمية** | Major, Level |
| **التحقق** | VerificationCode, PasswordResetToken |
| **المقررات** | Course, InstructorCourse |
| **المحتوى** | LectureFile |
| **الإشعارات** | Notification, NotificationRecipient, UserActivity |
| **الذكاء الاصطناعي** | AICache |

---

## 🔐 نظام الصلاحيات (RBAC)

### الأدوار الافتراضية

| الدور | الصلاحيات |
|-------|----------|
| **Admin** | جميع الصلاحيات |
| **Instructor** | رفع/تعديل/حذف الملفات، إرسال الإشعارات |
| **Student** | عرض/تحميل الملفات، استخدام AI |

### الصلاحيات المتاحة

- `can_upload_file` - رفع الملفات
- `can_delete_own_file` - حذف ملفاته
- `can_delete_any_file` - حذف أي ملف
- `can_send_notification` - إرسال الإشعارات
- `can_use_ai_summary` - استخدام التلخيص الذكي
- `can_use_ai_questions` - توليد الأسئلة

---

## 🤖 محرك الذكاء الاصطناعي

### الوظائف المتاحة

1. **توليد الملخصات**: تلخيص المحتوى بثلاثة مستويات (قصير، متوسط، طويل)
2. **توليد الأسئلة**: إنشاء أسئلة اختبارية (اختيار من متعدد، صح/خطأ، مقالي)
3. **استخراج المفاهيم**: تحديد المفاهيم الرئيسية من المحتوى

### نظام الكاش

يتم تخزين استجابات AI في كاش لتحسين الأداء وتقليل التكلفة:
- صلاحية الكاش: 7 أيام
- تتبع عدد الاستخدامات
- إبطال تلقائي عند تحديث الملف

---

## 📁 هيكل الملفات

```
apps/
├── users/
│   ├── models.py      # User, Role, Permission, Major, Level
│   ├── services.py    # AuthService, PermissionService, UserService
│   ├── views.py       # Login, Register, Dashboard, Profile
│   └── admin.py       # Django Admin Configuration
├── courses/
│   ├── models.py      # Course, InstructorCourse
│   └── admin.py
├── content/
│   ├── models.py      # LectureFile
│   ├── services.py    # FileService
│   └── admin.py
├── notifications/
│   ├── models.py      # Notification, NotificationRecipient, UserActivity
│   ├── services.py    # NotificationService, ActivityService
│   └── admin.py
└── ai_engine/
    ├── models.py      # AICache
    ├── gemini_client.py  # GeminiClient, AIService
    └── admin.py
```

---

## 🧪 الاختبار

```powershell
# تشغيل جميع الاختبارات
python manage.py test

# تشغيل اختبارات تطبيق معين
python manage.py test apps.users

# مع تغطية الكود
coverage run manage.py test
coverage report
```

---

## 📝 المساهمة

1. Fork المستودع
2. إنشاء فرع للميزة (`git checkout -b feature/amazing-feature`)
3. Commit التغييرات (`git commit -m 'Add amazing feature'`)
4. Push للفرع (`git push origin feature/amazing-feature`)
5. فتح Pull Request

---

## 📄 الترخيص

هذا المشروع مرخص تحت رخصة MIT - انظر ملف [LICENSE](LICENSE) للتفاصيل.

---

## 👥 فريق التطوير

- **Moain Alabbasi** - المطور الرئيسي

---

## 📞 الدعم

للمساعدة أو الاستفسارات، يرجى فتح Issue في المستودع.

---

<div align="center">

**صُنع بـ ❤️ لخدمة التعليم الأكاديمي**

</div>
