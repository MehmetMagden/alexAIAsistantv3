import asyncio
import json
import sys
import traceback
from typing import Dict, Any, List
from io import StringIO
import contextlib
from gmail_super_toolkit import GmailSuperToolkit, ALEX_FUNCTION_CATALOG

# =============================================================================
# ALEX AI - DYNAMIC CODE EXECUTION ENGINE
# Alex'in yazdığı Python kodlarını güvenli şekilde çalıştıran motor
# =============================================================================

class AlexCodeExecutor:
    """
    Alex AI'ın dinamik olarak yazdığı kodları güvenli şekilde çalıştıran motor.
    
    Özellikler:
    - Sandboxed execution (güvenli ortam)
    - Gmail API erişimi
    - Error handling ve logging
    - Result parsing ve formatting
    - Execution time limits
    """
    
    def __init__(self, gmail_toolkit: GmailSuperToolkit):
        self.gmail = gmail_toolkit
        self.execution_history = []
        
    async def execute_alex_code(self, 
                               generated_code: str, 
                               user_request: str,
                               timeout: int = 30) -> Dict[str, Any]:
        """
        Alex'in yazdığı kodu güvenli şekilde çalıştır
        
        Args:
            generated_code: Alex'in yazdığı Python kodu
            user_request: Kullanıcının orijinal isteği
            timeout: Maksimum çalışma süresi (saniye)
            
        Returns:
            {
                'success': bool,
                'result': Any,
                'output': str,
                'error': str,
                'execution_time': float,
                'code_used': str
            }
        """
        
        start_time = asyncio.get_event_loop().time()
        
        # Güvenlik kontrolü
        if not self._is_code_safe(generated_code):
            return {
                'success': False,
                'result': None,
                'output': '',
                'error': 'Code contains unsafe operations',
                'execution_time': 0,
                'code_used': generated_code
            }
        
        # Output yakalama için StringIO
        captured_output = StringIO()
        
        try:
            # Güvenli execution environment hazırla
            safe_globals = self._create_safe_environment()
            
            # Kodu çalıştır
            with contextlib.redirect_stdout(captured_output):
                with contextlib.redirect_stderr(captured_output):
                    # Timeout ile çalıştır
                    result = await asyncio.wait_for(
                        self._execute_in_thread(generated_code, safe_globals),
                        timeout=timeout
                    )
            
            execution_time = asyncio.get_event_loop().time() - start_time
            output = captured_output.getvalue()
            
            # Execution history'ye kaydet
            self._log_execution(user_request, generated_code, result, True)
            
            return {
                'success': True,
                'result': result,
                'output': output,
                'error': None,
                'execution_time': execution_time,
                'code_used': generated_code
            }
            
        except asyncio.TimeoutError:
            return {
                'success': False,
                'result': None,
                'output': captured_output.getvalue(),
                'error': f'Code execution timed out after {timeout} seconds',
                'execution_time': timeout,
                'code_used': generated_code
            }
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            error_msg = f"{type(e).__name__}: {str(e)}"
            
            # Error'u da logla
            self._log_execution(user_request, generated_code, None, False, error_msg)
            
            return {
                'success': False,
                'result': None,
                'output': captured_output.getvalue(),
                'error': error_msg,
                'execution_time': execution_time,
                'code_used': generated_code
            }
    
    async def _execute_in_thread(self, code: str, safe_globals: Dict) -> Any:
        """Kodu ayrı thread'de çalıştır"""
        def run_code():
            local_vars = {}
            exec(code, safe_globals, local_vars)
            
            # Eğer 'result' değişkeni varsa onu döndür
            if 'result' in local_vars:
                return local_vars['result']
            
            # Yoksa son değişkeni döndür
            if local_vars:
                return list(local_vars.values())[-1]
            
            return None
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, run_code)
    
    def _create_safe_environment(self) -> Dict[str, Any]:
        """Güvenli execution environment oluştur"""
        
        # Gmail toolkit fonksiyonlarını hazırla
        gmail_functions = {
            'search_emails': self.gmail.search_emails,
            'get_email_details': self.gmail.get_email_details,
            'get_multiple_emails': self.gmail.get_multiple_emails,
            'analyze_sender_frequency': self.gmail.analyze_sender_frequency,
            'find_unanswered_emails': self.gmail.find_unanswered_emails,
            'detect_spam_candidates': self.gmail.detect_spam_candidates,
            'generate_email_statistics': self.gmail.generate_email_statistics,
            'mark_as_read': self.gmail.mark_as_read,
            'delete_emails': self.gmail.delete_emails,
            'send_email': self.gmail.send_email
        }
        
        # Güvenli built-in fonksiyonlar
        safe_builtins = {
            'len': len,
            'str': str,
            'int': int,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict,
            'tuple': tuple,
            'set': set,
            'min': min,
            'max': max,
            'sum': sum,
            'sorted': sorted,
            'reversed': reversed,
            'enumerate': enumerate,
            'zip': zip,
            'range': range,
            'print': print,
            'type': type,
            'isinstance': isinstance,
            'hasattr': hasattr,
            'getattr': getattr,
            'abs': abs,
            'round': round
        }
        
        # Güvenli modüller
        safe_modules = {
            'json': json,
            'datetime': __import__('datetime'),
            're': __import__('re'),
            'math': __import__('math'),
            'statistics': __import__('statistics')
        }
        
        return {
            **safe_builtins,
            **gmail_functions,
            **safe_modules,
            'gmail': self.gmail,  # Direkt erişim için
            'FUNCTION_CATALOG': ALEX_FUNCTION_CATALOG
        }
    
    def _is_code_safe(self, code: str) -> bool:
        """Kodun güvenli olup olmadığını kontrol et"""
        
        # Yasaklı operasyonlar
        forbidden_patterns = [
            'import os',
            'import sys', 
            'import subprocess',
            'import shutil',
            '__import__',
            'eval(',
            'exec(',
            'compile(',
            'open(',
            'file(',
            'input(',
            'raw_input(',
            'reload(',
            'globals(',
            'locals(',
            'vars(',
            'dir(',
            'delattr',
            'setattr',
            'hasattr',
            '__',  # Dunder methods
            'while True:',  # Sonsuz döngü
            'for i in range(999'  # Çok büyük döngüler
        ]
        
        code_lower = code.lower()
        
        for pattern in forbidden_patterns:
            if pattern.lower() in code_lower:
                return False
        
        # Satır sayısı kontrolü (çok uzun kodları engelle)
        if len(code.split('\n')) > 50:
            return False
            
        return True
    
    def _log_execution(self, 
                      user_request: str, 
                      code: str, 
                      result: Any, 
                      success: bool, 
                      error: str = None):
        """Execution'ı logla"""
        
        log_entry = {
            'timestamp': asyncio.get_event_loop().time(),
            'user_request': user_request,
            'generated_code': code,
            'success': success,
            'result_type': type(result).__name__ if result else None,
            'error': error
        }
        
        self.execution_history.append(log_entry)
        
        # Son 100 execution'ı tut
        if len(self.execution_history) > 100:
            self.execution_history = self.execution_history[-100:]
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Execution istatistiklerini döndür"""
        
        if not self.execution_history:
            return {'total_executions': 0}
        
        total = len(self.execution_history)
        successful = sum(1 for entry in self.execution_history if entry['success'])
        
        return {
            'total_executions': total,
            'successful_executions': successful,
            'success_rate': round(successful / total * 100, 2),
            'recent_executions': self.execution_history[-10:]  # Son 10 execution
        }

# =============================================================================
# ALEX İÇİN KOD GENERATION HELPER
# =============================================================================

class AlexCodeGenerator:
    """
    Alex'in kullanıcı isteklerini Python koduna çevirmesi için yardımcı sınıf
    """
    
    @staticmethod
    def generate_code_template(user_request: str, available_functions: List[str]) -> str:
        """
        Kullanıcı isteğine göre kod template'i oluştur
        Bu template Alex'e rehberlik edecek
        """
        
        template = f"""
# Alex AI - Generated Code for: "{user_request}"
# Available functions: {', '.join(available_functions)}

# Step 1: Connect to Gmail (already connected)
# gmail object is available

# Step 2: Analyze the request and choose appropriate functions
# User wants: {user_request}

# Step 3: Execute the operations
try:
    # Your code here
    # Use functions like:
    # - search_emails() for finding emails
    # - get_email_details() for detailed info
    # - analyze_sender_frequency() for statistics
    # - etc.
    
    result = "Your analysis result here"
    
except Exception as e:
    result = f"Error: {{e}}"

# Step 4: Return the result
print(f"Analysis complete: {{result}}")
"""
        
        return template.strip()

# =============================================================================
# USAGE EXAMPLES FOR ALEX
# =============================================================================

ALEX_CODE_EXAMPLES = {
    "sender_analysis": """
# Analyze top senders in last 30 days
sender_stats = analyze_sender_frequency(30)
result = f"Top 5 senders: {list(sender_stats.items())[:5]}"
print(result)
""",
    
    "spam_detection": """
# Find potential spam emails
spam_candidates = detect_spam_candidates(50)
result = f"Found {len(spam_candidates)} potential spam emails"
for spam in spam_candidates[:3]:
    print(f"- {spam['subject']} (Score: {spam.get('spam_score', 0)})")
""",
    
    "unanswered_important": """
# Find unanswered important emails
unanswered = find_unanswered_emails(7)
result = f"You have {len(unanswered)} unanswered important emails:"
for email in unanswered:
    print(f"- From: {email['from']}")
    print(f"  Subject: {email['subject']}")
""",
    
    "email_statistics": """
# Generate comprehensive email statistics
stats = generate_email_statistics(30)
result = f"Email Stats (30 days):"
print(f"Total emails: {stats['total_emails']}")
print(f"Unread: {stats['unread_emails']}")
print(f"Average per day: {stats['average_per_day']}")
print(f"Top sender: {list(stats['top_senders'].items())[0] if stats['top_senders'] else 'None'}")
"""
}