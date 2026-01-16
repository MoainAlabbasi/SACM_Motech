"""
عميل Google Gemini API لمشروع S-ACM.
Gemini AI Client

يوفر واجهة للتفاعل مع Gemini API لتوليد الملخصات والأسئلة.
"""

import json
import logging
import time
from typing import Optional, Dict, Any, List

from django.conf import settings

logger = logging.getLogger(__name__)


class GeminiClient:
    """
    عميل للتفاعل مع Google Gemini API.
    
    يوفر وظائف:
    - توليد ملخصات للمحتوى
    - توليد أسئلة اختبارية
    - إثراء المحتوى
    """
    
    def __init__(self):
        """تهيئة العميل."""
        self.api_key = getattr(settings, 'GEMINI_API_KEY', '')
        self.model = None
        self._initialized = False
        
        if self.api_key:
            self._initialize_client()
    
    def _initialize_client(self) -> bool:
        """
        تهيئة اتصال Gemini.
        
        Returns:
            True إذا نجحت التهيئة
        """
        try:
            import google.generativeai as genai
            
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            self._initialized = True
            logger.info("تم تهيئة Gemini API بنجاح")
            return True
        except ImportError:
            logger.error("مكتبة google-generativeai غير مثبتة")
            return False
        except Exception as e:
            logger.error(f"فشل تهيئة Gemini API: {e}")
            return False
    
    def is_available(self) -> bool:
        """
        التحقق من توفر الخدمة.
        
        Returns:
            True إذا كانت الخدمة متاحة
        """
        return self._initialized and self.model is not None
    
    def generate_summary(
        self,
        file_id: int,
        content: str,
        length: str = 'medium'
    ) -> Optional[str]:
        """
        توليد ملخص للمحتوى.
        
        Args:
            file_id: معرف الملف
            content: المحتوى المراد تلخيصه
            length: طول الملخص ('short', 'medium', 'long')
            
        Returns:
            الملخص أو None في حالة الفشل
        """
        from .models import AICache
        
        # التحقق من الكاش أولاً
        params = {'length': length}
        cached = AICache.get_cached_response(file_id, 'summary', params)
        if cached:
            return cached.response_content
        
        if not self.is_available():
            logger.warning("Gemini API غير متاح")
            return None
        
        # تحديد طول الملخص
        length_instructions = {
            'short': 'قدم ملخصاً موجزاً في 3-5 جمل.',
            'medium': 'قدم ملخصاً متوسطاً في 2-3 فقرات.',
            'long': 'قدم ملخصاً تفصيلياً في 5-7 فقرات.'
        }
        
        prompt = f"""
        أنت مساعد أكاديمي متخصص في تلخيص المحتوى التعليمي.
        
        المهمة: قم بتلخيص المحتوى التالي باللغة العربية.
        
        {length_instructions.get(length, length_instructions['medium'])}
        
        المحتوى:
        {content[:10000]}  # تحديد الحد الأقصى للنص
        
        الملخص:
        """
        
        try:
            start_time = time.time()
            response = self.model.generate_content(prompt)
            response_time = time.time() - start_time
            
            if response and response.text:
                summary = response.text.strip()
                
                # حفظ في الكاش
                from apps.content.models import LectureFile
                try:
                    file = LectureFile.objects.get(id=file_id)
                    AICache.set_cached_response(
                        file=file,
                        request_type='summary',
                        response_content=summary,
                        params=params,
                        response_time=response_time
                    )
                except LectureFile.DoesNotExist:
                    pass
                
                logger.info(f"تم توليد ملخص للملف {file_id} في {response_time:.2f}s")
                return summary
            
            return None
            
        except Exception as e:
            logger.error(f"خطأ في توليد الملخص: {e}")
            return None
    
    def generate_questions(
        self,
        file_id: int,
        content: str,
        question_type: str = 'MCQ',
        difficulty: str = 'medium',
        count: int = 5
    ) -> Optional[Dict[str, Any]]:
        """
        توليد أسئلة اختبارية.
        
        Args:
            file_id: معرف الملف
            content: المحتوى
            question_type: نوع الأسئلة ('MCQ', 'TrueFalse', 'Essay')
            difficulty: مستوى الصعوبة ('easy', 'medium', 'hard')
            count: عدد الأسئلة
            
        Returns:
            قاموس بالأسئلة أو None في حالة الفشل
        """
        from .models import AICache
        
        # التحقق من الكاش أولاً
        params = {
            'question_type': question_type,
            'difficulty': difficulty,
            'count': count
        }
        cached = AICache.get_cached_response(file_id, 'questions', params)
        if cached:
            try:
                return json.loads(cached.response_content)
            except json.JSONDecodeError:
                pass
        
        if not self.is_available():
            logger.warning("Gemini API غير متاح")
            return None
        
        # تحديد نوع الأسئلة
        type_instructions = {
            'MCQ': '''
            أنشئ أسئلة اختيار من متعدد بالتنسيق التالي:
            - كل سؤال له 4 خيارات (أ، ب، ج، د)
            - حدد الإجابة الصحيحة
            ''',
            'TrueFalse': '''
            أنشئ أسئلة صح/خطأ بالتنسيق التالي:
            - عبارة واضحة
            - الإجابة: صح أو خطأ
            - تفسير مختصر
            ''',
            'Essay': '''
            أنشئ أسئلة مقالية بالتنسيق التالي:
            - سؤال مفتوح
            - نقاط الإجابة المتوقعة
            '''
        }
        
        difficulty_instructions = {
            'easy': 'أسئلة سهلة تختبر الفهم الأساسي.',
            'medium': 'أسئلة متوسطة تختبر الفهم والتطبيق.',
            'hard': 'أسئلة صعبة تختبر التحليل والتقييم.'
        }
        
        prompt = f"""
        أنت مساعد أكاديمي متخصص في إنشاء الأسئلة الاختبارية.
        
        المهمة: أنشئ {count} أسئلة باللغة العربية بناءً على المحتوى التالي.
        
        نوع الأسئلة: {type_instructions.get(question_type, type_instructions['MCQ'])}
        
        مستوى الصعوبة: {difficulty_instructions.get(difficulty, difficulty_instructions['medium'])}
        
        المحتوى:
        {content[:10000]}
        
        أرجع الأسئلة بتنسيق JSON كالتالي:
        {{
            "questions": [
                {{
                    "question": "نص السؤال",
                    "options": ["أ) ...", "ب) ...", "ج) ...", "د) ..."],  // للاختيار من متعدد فقط
                    "correct_answer": "الإجابة الصحيحة",
                    "explanation": "شرح مختصر"
                }}
            ]
        }}
        """
        
        try:
            start_time = time.time()
            response = self.model.generate_content(prompt)
            response_time = time.time() - start_time
            
            if response and response.text:
                # محاولة استخراج JSON
                text = response.text.strip()
                
                # إزالة علامات الكود إن وجدت
                if text.startswith('```json'):
                    text = text[7:]
                if text.startswith('```'):
                    text = text[3:]
                if text.endswith('```'):
                    text = text[:-3]
                
                try:
                    questions_data = json.loads(text.strip())
                    
                    # حفظ في الكاش
                    from apps.content.models import LectureFile
                    try:
                        file = LectureFile.objects.get(id=file_id)
                        AICache.set_cached_response(
                            file=file,
                            request_type='questions',
                            response_content=json.dumps(questions_data, ensure_ascii=False),
                            params=params,
                            response_time=response_time
                        )
                    except LectureFile.DoesNotExist:
                        pass
                    
                    logger.info(f"تم توليد {count} أسئلة للملف {file_id} في {response_time:.2f}s")
                    return questions_data
                    
                except json.JSONDecodeError as e:
                    logger.error(f"فشل تحليل JSON: {e}")
                    # إرجاع النص الخام كبديل
                    return {'raw_text': text, 'questions': []}
            
            return None
            
        except Exception as e:
            logger.error(f"خطأ في توليد الأسئلة: {e}")
            return None
    
    def extract_key_concepts(
        self,
        content: str,
        max_concepts: int = 10
    ) -> Optional[List[str]]:
        """
        استخراج المفاهيم الرئيسية من المحتوى.
        
        Args:
            content: المحتوى
            max_concepts: الحد الأقصى للمفاهيم
            
        Returns:
            قائمة بالمفاهيم أو None
        """
        if not self.is_available():
            return None
        
        prompt = f"""
        استخرج أهم {max_concepts} مفاهيم رئيسية من المحتوى التالي.
        
        أرجع المفاهيم كقائمة JSON:
        ["مفهوم 1", "مفهوم 2", ...]
        
        المحتوى:
        {content[:5000]}
        """
        
        try:
            response = self.model.generate_content(prompt)
            
            if response and response.text:
                text = response.text.strip()
                
                # إزالة علامات الكود
                if text.startswith('```'):
                    text = text.split('\n', 1)[1] if '\n' in text else text[3:]
                if text.endswith('```'):
                    text = text[:-3]
                
                return json.loads(text.strip())
            
            return None
            
        except Exception as e:
            logger.error(f"خطأ في استخراج المفاهيم: {e}")
            return None


class AIService:
    """
    خدمة الذكاء الاصطناعي العامة.
    
    توفر واجهة موحدة لجميع وظائف AI.
    """
    
    _client: Optional[GeminiClient] = None
    
    @classmethod
    def get_client(cls) -> GeminiClient:
        """
        الحصول على عميل Gemini (Singleton).
        
        Returns:
            كائن GeminiClient
        """
        if cls._client is None:
            cls._client = GeminiClient()
        return cls._client
    
    @classmethod
    def generate_summary(
        cls,
        file_id: int,
        content: str,
        length: str = 'medium',
        user: Optional['User'] = None
    ) -> Optional[str]:
        """
        توليد ملخص مع تسجيل النشاط.
        
        Args:
            file_id: معرف الملف
            content: المحتوى
            length: طول الملخص
            user: المستخدم (اختياري)
            
        Returns:
            الملخص أو None
        """
        client = cls.get_client()
        summary = client.generate_summary(file_id, content, length)
        
        # تسجيل النشاط
        if user and summary:
            from apps.notifications.models import UserActivity
            from apps.content.models import LectureFile
            
            try:
                file = LectureFile.objects.get(id=file_id)
                UserActivity.log(
                    user=user,
                    activity_type='AI_Summary',
                    file=file,
                    description=f"طلب ملخص ({length})"
                )
            except LectureFile.DoesNotExist:
                pass
        
        return summary
    
    @classmethod
    def generate_questions(
        cls,
        file_id: int,
        content: str,
        question_type: str = 'MCQ',
        difficulty: str = 'medium',
        count: int = 5,
        user: Optional['User'] = None
    ) -> Optional[Dict[str, Any]]:
        """
        توليد أسئلة مع تسجيل النشاط.
        
        Args:
            file_id: معرف الملف
            content: المحتوى
            question_type: نوع الأسئلة
            difficulty: مستوى الصعوبة
            count: عدد الأسئلة
            user: المستخدم (اختياري)
            
        Returns:
            قاموس بالأسئلة أو None
        """
        client = cls.get_client()
        questions = client.generate_questions(
            file_id, content, question_type, difficulty, count
        )
        
        # تسجيل النشاط
        if user and questions:
            from apps.notifications.models import UserActivity
            from apps.content.models import LectureFile
            
            try:
                file = LectureFile.objects.get(id=file_id)
                UserActivity.log(
                    user=user,
                    activity_type='AI_Questions',
                    file=file,
                    description=f"طلب {count} أسئلة ({question_type}, {difficulty})"
                )
            except LectureFile.DoesNotExist:
                pass
        
        return questions
