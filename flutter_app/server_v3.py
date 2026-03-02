import asyncio
import httpx
import json
import smtplib
import imaplib
import email
import os
import whisper
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.header import decode_header
from fastapi import FastAPI, Request, UploadFile, File, Header, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List

# =============================================================================
# YENİ: ALEX'İN SÜPER GÜÇLERİ İÇİN İMPORTLAR
# =============================================================================
from gmail_super_toolkit import GmailSuperToolkit, ALEX_FUNCTION_CATALOG
from alex_code_executor import AlexCodeExecutor, AlexCodeGenerator, ALEX_CODE_EXAMPLES

# =============================================================================
# KONFIGÜRASYON VE GÜVENLİK AYARLARI
# =============================================================================

load_dotenv()
app = FastAPI(title="Alex AI Backend - Super Powered", version="3.0")

# GÜVENLİK: API Key koruması
API_KEY = "Anil"

# GPU çakışmasını önleyen kilit ve global değişkenler
model_lock = asyncio.Lock()
last_sender_email = ""
last_email_subject = ""

# YENİ: Alex'in süper güçleri için global objeler
gmail_toolkit = None
code_executor = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# E-POSTA YÖNETİM FONKSİYONLARI (ESKİ + YENİ)
# =============================================================================

def get_email_credentials():
    """
    .env dosyasından Gmail bilgilerini al
    Returns: (email, app_password) tuple
    """
    email_addr = os.getenv('GMAIL_EMAIL')
    password = os.getenv('GMAIL_APP_PASSWORD')
    if not email_addr or not password:
        raise ValueError("E-mail bilgileri .env dosyasında bulunamadı!")
    return email_addr, password

def initialize_alex_superpowers(email_addr: str, app_password: str):
    """
    Alex'in süper güçlerini başlat
    """
    global gmail_toolkit, code_executor
    
    try:
        # Gmail Super Toolkit'i başlat
        gmail_toolkit = GmailSuperToolkit(email_addr, app_password)
        connection_result = gmail_toolkit.connect()
        
        if connection_result != True:
            print(f"⚠️ Gmail connection failed: {connection_result}")
            return False
        
        # Code Executor'ı başlat
        code_executor = AlexCodeExecutor(gmail_toolkit)
        
        print("🚀 Alex AI Super Powers ACTIVATED!")
        print("📧 Gmail Super Toolkit: ✅")
        print("💻 Code Executor: ✅")
        print("🧠 Function Catalog: ✅")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to initialize Alex superpowers: {e}")
        return False

def send_real_email(to_email, body, subject="Alex AI - Response", user_email=None, app_pass=None):
    """
    Gerçek e-posta gönderme fonksiyonu (ESKİ - Korundu)
    """
    try:
        if not user_email or not app_pass:
            user_email, app_pass = get_email_credentials()
            
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = user_email
        msg['To'] = to_email
        
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(user_email, app_pass)
            server.send_message(msg)
        return "BAŞARILI"
    except Exception as e:
        return f"HATA: {e}"

def get_recent_emails(count=5, user_email=None, app_pass=None, only_unread=False):
    """
    Son e-postaları çek (ESKİ - Basit versiyon korundu)
    """
    global last_sender_email, last_email_subject
    
    try:
        if not user_email or not app_pass:
            user_email, app_pass = get_email_credentials()
            
        print(f"--- [LOG] Fetching {'unread' if only_unread else 'recent'} emails for: {user_email} ---")
        
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(user_email, app_pass)
        mail.select("inbox")
        
        search_criteria = 'UNSEEN' if only_unread else 'ALL'
        _, messages = mail.search(None, search_criteria)
        
        if not messages[0]: 
            return "Your inbox is empty." if not only_unread else "No unread emails found."
        
        email_ids = messages[0].split()[-count:]
        email_ids.reverse()
        
        full_context = ""
        
        for index, e_id in enumerate(email_ids, 1):
            _, data = mail.fetch(e_id, "(RFC822)")
            msg = email.message_from_bytes(data[0][1])
            
            subject = decode_header(msg["Subject"])[0][0]
            if isinstance(subject, bytes): 
                subject = subject.decode()
            sender = msg.get("From")
            
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode(errors='ignore')
                        break
            else:
                body = msg.get_payload(decode=True).decode(errors='ignore')
            
            if index == 1:
                target_email = sender.split('<')[-1].replace('>', '').strip() if '<' in sender else sender
                last_sender_email = target_email
                last_email_subject = subject if subject.lower().startswith("re:") else f"Re: {subject}"
            
            full_context += f"\n--- EMAIL {index} ---\n"
            full_context += f"FROM: {sender}\n"
            full_context += f"SUBJECT: {subject}\n"
            full_context += f"CONTENT: {body[:400]}...\n"
            full_context += f"--- END EMAIL {index} ---\n"

        mail.logout()
        return full_context
    
    except Exception as e:
        print(f"--- [ERROR] Mail çekme hatası: {e} ---")
        return f"Failed to fetch emails: {str(e)}"

# =============================================================================
# YENİ: ALEX'İN SÜPER PROMPT MÜHENDİSLİĞİ
# =============================================================================

def get_super_dynamic_prompt(user_name: str, is_secretary: bool = False):
    """
    Alex'in süper güçleri ile donatılmış gelişmiş prompt
    """
    
    # Temel davranış kuralları
    base_rules = f"""
IDENTITY: Your name is Alex. You are the SUPER-POWERED AI Assistant to {user_name}.
You have ADVANCED EMAIL MANAGEMENT CAPABILITIES through code generation and execution.

CRITICAL RULES:
1. NEVER invent fake emails, meetings, or information
2. ONLY use information from [SYSTEM INFO] sections or your code execution results
3. If no email data is provided, offer to check their inbox

SUPER POWERS - CODE GENERATION:
You can write and execute Python code to perform advanced email operations:

AVAILABLE FUNCTIONS:
{json.dumps(ALEX_FUNCTION_CATALOG, indent=2)}

CODE EXAMPLES:
{json.dumps(ALEX_CODE_EXAMPLES, indent=2)}

WHEN TO USE CODE GENERATION:
- User asks for complex analysis (statistics, trends, patterns)
- User wants bulk operations (delete spam, organize emails)
- User needs custom searches or filters
- User requests data that requires computation

HOW TO USE CODE GENERATION:
1. Analyze user request
2. Write Python code using available functions
3. Use ACTION: EXECUTE_CODE followed by your Python code
4. Interpret and explain results to user

EXAMPLE CODE GENERATION:
User: "Who sends me the most emails?"
Your response: "I'll analyze your email senders for you.

ACTION: EXECUTE_CODE
```python
# Analyze sender frequency for last 30 days
sender_stats = analyze_sender_frequency(30)
result = f"Top 5 senders in last 30 days:"
for sender, count in list(sender_stats.items())[:5]:
    result += f"\\n- {sender}: {count} emails"
print(result)
```

Let me run this analysis..."

EMAIL ANALYSIS: When provided with email data, categorize as Important/Regular
REFINEMENT: If user asks to modify a draft, improve the previous version
"""

    if is_secretary:
        return base_rules + f"""
EMAIL DRAFTING: Write as Alex on behalf of {user_name} (Third person: "{user_name} asked me to...")
SIGNATURE: Sign emails as "Alex, Assistant to {user_name}"
"""
    else:
        return base_rules + f"""
EMAIL DRAFTING: Write in {user_name.upper()}'S VOICE (First person: "I", "me")
SIGNATURE: Sign emails as "{user_name}"
"""

# =============================================================================
# API MODELLERI
# =============================================================================

class GenerateRequest(BaseModel):
    messages: List[dict]
    user_name: str = "User"
    user_email: str = ""
    app_pass: str = ""
    is_secretary: bool = False

# =============================================================================
# WHISPER MODEL
# =============================================================================

whisper_model = whisper.load_model("base")

# =============================================================================
# YENİ: SÜPER GÜÇLERİ İLE DONATILMIŞ ANA ENDPOINT
# =============================================================================

@app.post("/generate")
async def generate(request: GenerateRequest, x_api_key: str = Header(None)):
    """
    Alex AI'ın süper güçleri ile donatılmış ana endpoint
    - Eski tüm özellikler korundu
    - YENİ: Dinamik kod yazma ve çalıştırma
    - YENİ: Gelişmiş email analizleri
    - YENİ: Toplu işlemler
    """
    
    # GÜVENLİK: API Key kontrolü
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized access!")
    
    print(f"\n--- [NEW REQUEST] User: {request.user_name}, Mode: {'Secretary' if request.is_secretary else 'Direct'} ---")
    
    # E-posta bilgilerini hazırla
    try:
        default_email, default_pass = get_email_credentials()
    except ValueError:
        default_email, default_pass = "", ""
    
    email_to_use = request.user_email if request.user_email else default_email
    pass_to_use = request.app_pass if request.app_pass else default_pass
    
    # YENİ: Alex'in süper güçlerini başlat (ilk kez çalışıyorsa)
    global gmail_toolkit, code_executor
    if not gmail_toolkit or not code_executor:
        print("🚀 Initializing Alex superpowers...")
        if not initialize_alex_superpowers(email_to_use, pass_to_use):
            print("❌ Failed to initialize superpowers, falling back to basic mode")
    
    # Kullanıcının son mesajını analiz et
    last_user_msg = request.messages[-1]['content'].lower()
    mail_context = ""
    
    # MAİL ÇEKME MANTIGI (ESKİ - Korundu)
    mail_keywords = ["inbox", "email", "mail", "check", "read", "unread", "triage", "summarize", "what's new"]
    unread_keywords = ["unread", "new", "triage"]
    
    # YENİ: Gelişmiş analiz tetikleyicileri
    advanced_keywords = ["analyze", "statistics", "stats", "who sends", "most emails", "spam", "delete", "organize", "pattern", "trend"]
    
    if any(keyword in last_user_msg for keyword in mail_keywords):
        print("--- [INFO] Mail çekme tetiklendi ---")
        
        only_unread = any(keyword in last_user_msg for keyword in unread_keywords)
        count = 10 if only_unread else 5
        
        mail_data = get_recent_emails(
            count=count, 
            user_email=email_to_use, 
            app_pass=pass_to_use, 
            only_unread=only_unread
        )
        
        mail_context = f"\n[SYSTEM INFO - EMAILS]:\n{mail_data}"
    
    # YENİ: Gelişmiş analiz isteği kontrolü
    needs_code_execution = any(keyword in last_user_msg for keyword in advanced_keywords)
    if needs_code_execution and gmail_toolkit and code_executor:
        mail_context += f"\n[SYSTEM INFO - ADVANCED ANALYSIS AVAILABLE]: Alex can write and execute code for complex email operations."
    
    # PROMPT OLUŞTURMA (YENİ - Süper güçlerle)
    system_identity = get_super_dynamic_prompt(request.user_name, request.is_secretary)
    full_prompt = f"{system_identity}\n\n"
    
    # Sohbet geçmişini ekle
    for m in request.messages:
        full_prompt += f"{m['role']}: {m['content']}\n"
    
    # Mail verilerini ekle (varsa)
    if mail_context:
        full_prompt += mail_context
    
    # OLLAMA STREAMING FONKSİYONU (GELİŞTİRİLMİŞ)
    async def ollama_streamer():
        full_response = ""
        async with model_lock:
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    async with client.stream(
                        "POST", 
                        "http://localhost:11434/api/generate",
                        json={
                            "model": "llama3:8b", 
                            "prompt": full_prompt, 
                            "stream": True,
                            "options": {
                                "temperature": 0.6,
                                "top_p": 0.9,
                                "repeat_penalty": 1.1
                            }
                        }
                    ) as response:
                        async for line in response.aiter_lines():
                            if line.strip():
                                data = json.loads(line)
                                chunk = data.get("response", "")
                                if chunk:
                                    full_response += chunk
                                    yield chunk
                
                # YENİ: KOD ÇALIŞTIRMA KONTROLÜ
                if "ACTION: EXECUTE_CODE" in full_response and code_executor:
                    print("--- [SUPER POWER] Code execution triggered! ---")
                    
                    # Kodu ayıkla
                    code_parts = full_response.split("ACTION: EXECUTE_CODE")
                    if len(code_parts) > 1:
                        code_section = code_parts[1]
                        
                        # Python kod bloğunu bul
                        if "```python" in code_section:
                            code_start = code_section.find("```python") + 9
                            code_end = code_section.find("```", code_start)
                            if code_end != -1:
                                python_code = code_section[code_start:code_end].strip()
                                
                                # Kodu çalıştır
                                execution_result = await code_executor.execute_alex_code(
                                    python_code, 
                                    request.messages[-1]['content']
                                )
                                
                                # Sonucu stream'e ekle
                                if execution_result['success']:
                                    yield f"\n\n✅ **Code Execution Result:**\n{execution_result['output']}\n"
                                    if execution_result['result']:
                                        yield f"**Analysis Complete:** {execution_result['result']}\n"
                                else:
                                    yield f"\n\n❌ **Code Execution Failed:**\n{execution_result['error']}\n"
                
                # ESKİ: MAİL GÖNDERME KONTROLÜ (Korundu)
                if "ACTION: SEND_MAIL" in full_response:
                    print("--- [ACTION] Mail gönderme tetiklendi ---")
                    parts = full_response.split("ACTION: SEND_MAIL")
                    clean_body = parts[1].strip()
                    
                    if clean_body.lower().startswith("here is"):
                        lines = clean_body.split('\n')
                        if len(lines) > 1:
                            clean_body = '\n'.join(lines[1:]).strip()
                    
                    target_subject = last_email_subject if last_email_subject else "Alex AI Notification"
                    
                    if clean_body and last_sender_email:
                        print(f"--- [SENDING] To: {last_sender_email}, Subject: {target_subject} ---")
                        result = send_real_email(
                            last_sender_email, 
                            clean_body, 
                            target_subject, 
                            email_to_use, 
                            pass_to_use
                        )
                        print(f"--- [RESULT] {result} ---")
            
            except Exception as e:
                yield f"Network Error: {str(e)}"
    
    return StreamingResponse(ollama_streamer(), media_type="text/plain")

# =============================================================================
# YENİ: ALEX'İN İSTATİSTİKLERİNİ GÖRMEK İÇİN ENDPOINT
# =============================================================================

@app.get("/alex_stats")
async def get_alex_stats(x_api_key: str = Header(None)):
    """
    Alex'in süper güçlerinin istatistiklerini göster
    """
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized access!")
    
    if not code_executor:
        return {"error": "Alex superpowers not initialized"}
    
    stats = code_executor.get_execution_stats()
    
    return {
        "alex_superpowers": "ACTIVE",
        "gmail_toolkit": "CONNECTED" if gmail_toolkit else "DISCONNECTED",
        "code_executor": stats,
        "available_functions": len(ALEX_FUNCTION_CATALOG),
        "function_catalog": ALEX_FUNCTION_CATALOG
    }

# =============================================================================
# ESKİ ENDPOINT'LER (Korundu)
# =============================================================================

@app.post("/speech_to_text")
async def stt(file: UploadFile = File(...)):
    """
    Sesli komutları metne çevir (Whisper AI kullanarak)
    """
    try:
        with open("temp.webm", "wb") as f: 
            f.write(await file.read())
        result = whisper_model.transcribe("temp.webm")
        return {"text": result["text"]}
    except Exception as e:
        return {"error": str(e)}

# =============================================================================
# SUNUCU BAŞLATMA
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    print("🚀 Alex AI Backend v3.0 - SUPER POWERED!")
    print("📧 Email Management: ✅")
    print("🔒 API Security: ✅") 
    print("🤖 Anti-Hallucination: ✅")
    print("📱 Web & Mobile Ready: ✅")
    print("💻 CODE GENERATION: ✅")
    print("🧠 ADVANCED ANALYSIS: ✅")
    print("⚡ DYNAMIC EXECUTION: ✅")
    uvicorn.run(app, host="0.0.0.0", port=8000)