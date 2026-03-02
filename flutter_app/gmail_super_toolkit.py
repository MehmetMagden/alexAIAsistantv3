import imaplib
import smtplib
import email
import json
import re
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
from typing import List, Dict, Any, Optional
import base64

# =============================================================================
# ALEX AI - GMAIL SUPER TOOLKIT
# Bu dosya Alex'in Gmail üzerinde sonsuz hakimiyet kurması için gerekli
# tüm fonksiyonları içerir. Alex bu fonksiyonları kullanarak kendi kodunu yazacak.
# =============================================================================

class GmailSuperToolkit:
    """
    Alex AI'ın Gmail üzerinde tam kontrol sahibi olması için tasarlanmış
    süper güçlü araç kutusu. Alex bu sınıfı kullanarak:
    - Karmaşık email analizleri yapabilir
    - Otomatik kurallar oluşturabilir  
    - İstatistikler çıkarabilir
    - Toplu işlemler gerçekleştirebilir
    """
    
    def __init__(self, email_addr: str, app_password: str):
        self.email_addr = email_addr
        self.app_password = app_password
        self.imap = None
        self.smtp = None
    
    def connect(self):
        """Gmail'e bağlan"""
        try:
            self.imap = imaplib.IMAP4_SSL("imap.gmail.com")
            self.imap.login(self.email_addr, self.app_password)
            self.imap.select("inbox")
            return True
        except Exception as e:
            return f"Connection failed: {e}"
    
    def disconnect(self):
        """Bağlantıyı kapat"""
        if self.imap:
            self.imap.logout()
    
    # =============================================================================
    # TEMEL EMAIL İŞLEMLERİ
    # =============================================================================
    
    def search_emails(self, criteria: str = "ALL", limit: int = None) -> List[str]:
        """
        Gelişmiş email arama
        
        Criteria örnekleri:
        - "ALL": Tüm mailler
        - "UNSEEN": Okunmamış mailler  
        - "FROM john@example.com": Belirli göndericiden
        - "SUBJECT meeting": Konusunda 'meeting' geçen
        - "SINCE 01-Jan-2024": Belirli tarihten sonra
        - "BODY urgent": İçeriğinde 'urgent' geçen
        """
        try:
            _, messages = self.imap.search(None, criteria)
            email_ids = messages[0].split()
            
            if limit:
                email_ids = email_ids[-limit:]
                
            return [id.decode() for id in email_ids]
        except Exception as e:
            return f"Search failed: {e}"
    
    def get_email_details(self, email_id: str) -> Dict[str, Any]:
        """
        Email'in tüm detaylarını al
        Returns: {
            'id': email_id,
            'from': sender,
            'to': recipient, 
            'subject': subject,
            'date': date,
            'body': body_text,
            'html_body': html_content,
            'attachments': [attachment_list],
            'labels': [label_list],
            'is_read': boolean,
            'size': size_in_bytes
        }
        """
        try:
            _, data = self.imap.fetch(email_id, "(RFC822)")
            msg = email.message_from_bytes(data[0][1])
            
            # Header bilgileri
            subject = self._decode_header(msg.get("Subject", ""))
            from_addr = self._decode_header(msg.get("From", ""))
            to_addr = self._decode_header(msg.get("To", ""))
            date_str = msg.get("Date", "")
            
            # Body içeriği
            body_text = ""
            html_body = ""
            attachments = []
            
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get("Content-Disposition"))
                    
                    if content_type == "text/plain" and "attachment" not in content_disposition:
                        body_text = part.get_payload(decode=True).decode(errors='ignore')
                    elif content_type == "text/html" and "attachment" not in content_disposition:
                        html_body = part.get_payload(decode=True).decode(errors='ignore')
                    elif "attachment" in content_disposition:
                        filename = part.get_filename()
                        if filename:
                            attachments.append({
                                'filename': filename,
                                'content_type': content_type,
                                'size': len(part.get_payload(decode=True))
                            })
            else:
                body_text = msg.get_payload(decode=True).decode(errors='ignore')
            
            return {
                'id': email_id,
                'from': from_addr,
                'to': to_addr,
                'subject': subject,
                'date': date_str,
                'body': body_text,
                'html_body': html_body,
                'attachments': attachments,
                'size': len(str(msg))
            }
            
        except Exception as e:
            return {'error': f"Failed to get email details: {e}"}
    
    def get_multiple_emails(self, email_ids: List[str]) -> List[Dict[str, Any]]:
        """Birden fazla email'in detaylarını toplu olarak al"""
        emails = []
        for email_id in email_ids:
            email_data = self.get_email_details(email_id)
            emails.append(email_data)
        return emails
    
    # =============================================================================
    # GELİŞMİŞ ANALİZ FONKSİYONLARI
    # =============================================================================
    
    def analyze_sender_frequency(self, days: int = 30) -> Dict[str, int]:
        """
        Son X gün içinde en çok mail gönderen kişileri analiz et
        Returns: {'sender@email.com': mail_count, ...}
        """
        try:
            # Son X günün tarihini hesapla
            since_date = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
            
            # Tarihe göre arama
            email_ids = self.search_emails(f'SINCE {since_date}')
            
            sender_count = {}
            for email_id in email_ids:
                email_data = self.get_email_details(email_id)
                sender = email_data.get('from', '')
                
                # Email adresini temizle
                if '<' in sender:
                    sender = sender.split('<')[1].replace('>', '')
                
                sender_count[sender] = sender_count.get(sender, 0) + 1
            
            # Sıralı olarak döndür
            return dict(sorted(sender_count.items(), key=lambda x: x[1], reverse=True))
            
        except Exception as e:
            return {'error': f"Analysis failed: {e}"}
    
    def find_unanswered_emails(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Cevaplamadığın önemli mailleri bul
        """
        try:
            # Son X günün maillerini al
            since_date = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
            email_ids = self.search_emails(f'SINCE {since_date}')
            
            unanswered = []
            for email_id in email_ids:
                email_data = self.get_email_details(email_id)
                
                # Gelen mail mi kontrol et (TO alanında kullanıcının maili var mı)
                if self.email_addr.lower() in email_data.get('to', '').lower():
                    # Önemli kelimeler var mı kontrol et
                    important_keywords = ['urgent', 'important', 'asap', 'deadline', 'meeting', 'project']
                    subject = email_data.get('subject', '').lower()
                    body = email_data.get('body', '').lower()
                    
                    if any(keyword in subject or keyword in body for keyword in important_keywords):
                        unanswered.append(email_data)
            
            return unanswered
            
        except Exception as e:
            return [{'error': f"Unanswered analysis failed: {e}"}]
    
    def detect_spam_candidates(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Spam olabilecek mailleri tespit et
        """
        try:
            # Son mailleri al
            email_ids = self.search_emails("ALL", limit=limit)
            
            spam_candidates = []
            spam_indicators = [
                'winner', 'congratulations', 'free money', 'click here', 
                'limited time', 'act now', 'no obligation', 'risk free',
                'guarantee', 'amazing deal', 'special promotion'
            ]
            
            for email_id in email_ids:
                email_data = self.get_email_details(email_id)
                
                subject = email_data.get('subject', '').lower()
                body = email_data.get('body', '').lower()
                sender = email_data.get('from', '').lower()
                
                spam_score = 0
                
                # Spam göstergeleri say
                for indicator in spam_indicators:
                    if indicator in subject or indicator in body:
                        spam_score += 1
                
                # Şüpheli gönderici kontrolleri
                if any(suspicious in sender for suspicious in ['noreply', 'no-reply', 'donotreply']):
                    spam_score += 1
                
                # Çok fazla büyük harf
                if subject.isupper() or (len(subject) > 10 and subject.count('!') > 2):
                    spam_score += 1
                
                if spam_score >= 2:  # Eşik değeri
                    email_data['spam_score'] = spam_score
                    spam_candidates.append(email_data)
            
            return spam_candidates
            
        except Exception as e:
            return [{'error': f"Spam detection failed: {e}"}]
    
    # =============================================================================
    # OTOMATIK İŞLEMLER
    # =============================================================================
    
    def mark_as_read(self, email_ids: List[str]) -> bool:
        """Mailleri okundu olarak işaretle"""
        try:
            for email_id in email_ids:
                self.imap.store(email_id, '+FLAGS', '\\Seen')
            return True
        except Exception as e:
            return f"Mark as read failed: {e}"
    
    def delete_emails(self, email_ids: List[str]) -> bool:
        """Mailleri sil"""
        try:
            for email_id in email_ids:
                self.imap.store(email_id, '+FLAGS', '\\Deleted')
            self.imap.expunge()  # Kalıcı olarak sil
            return True
        except Exception as e:
            return f"Delete failed: {e}"
    
    def send_email(self, to_email: str, subject: str, body: str, html_body: str = None) -> bool:
        """Gelişmiş mail gönderme"""
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.email_addr
            msg['To'] = to_email
            
            # Text kısmı
            text_part = MIMEText(body, 'plain')
            msg.attach(text_part)
            
            # HTML kısmı (varsa)
            if html_body:
                html_part = MIMEText(html_body, 'html')
                msg.attach(html_part)
            
            # SMTP bağlantısı
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(self.email_addr, self.app_password)
                server.send_message(msg)
            
            return True
            
        except Exception as e:
            return f"Send failed: {e}"
    
    # =============================================================================
    # İSTATİSTİK VE RAPOR FONKSİYONLARI
    # =============================================================================
    
    def generate_email_statistics(self, days: int = 30) -> Dict[str, Any]:
        """
        Kapsamlı email istatistikleri oluştur
        """
        try:
            since_date = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
            
            # Tüm mailler
            all_emails = self.search_emails(f'SINCE {since_date}')
            
            # Okunmamış mailler
            unread_emails = self.search_emails(f'UNSEEN SINCE {since_date}')
            
            # Gönderici analizi
            sender_freq = self.analyze_sender_frequency(days)
            
            # Günlük dağılım
            daily_count = {}
            for email_id in all_emails[:50]:  # Performance için limit
                email_data = self.get_email_details(email_id)
                date_str = email_data.get('date', '')
                if date_str:
                    try:
                        # Tarihi parse et
                        date_obj = datetime.strptime(date_str.split(',')[1].strip()[:11], '%d %b %Y')
                        day_key = date_obj.strftime('%Y-%m-%d')
                        daily_count[day_key] = daily_count.get(day_key, 0) + 1
                    except:
                        pass
            
            return {
                'period_days': days,
                'total_emails': len(all_emails),
                'unread_emails': len(unread_emails),
                'read_percentage': round((len(all_emails) - len(unread_emails)) / len(all_emails) * 100, 2) if all_emails else 0,
                'top_senders': dict(list(sender_freq.items())[:10]),
                'daily_distribution': daily_count,
                'average_per_day': round(len(all_emails) / days, 2)
            }
            
        except Exception as e:
            return {'error': f"Statistics generation failed: {e}"}
    
    # =============================================================================
    # YARDIMCI FONKSİYONLAR
    # =============================================================================
    
    def _decode_header(self, header_value):
        """Email header'larını decode et"""
        if not header_value:
            return ""
        
        decoded = decode_header(header_value)[0][0]
        if isinstance(decoded, bytes):
            return decoded.decode(errors='ignore')
        return decoded

# =============================================================================
# ALEX İÇİN FONKSİYON KATALOĞU
# Alex bu fonksiyonları kullanarak kendi kodunu yazacak
# =============================================================================

ALEX_FUNCTION_CATALOG = {
    "email_search": {
        "function": "search_emails",
        "description": "Email ara - criteria ile filtreleme yapabilir",
        "parameters": ["criteria (str)", "limit (int)"],
        "examples": [
            "search_emails('FROM john@example.com')",
            "search_emails('SUBJECT meeting', limit=10)",
            "search_emails('UNSEEN')"
        ]
    },
    
    "email_details": {
        "function": "get_email_details", 
        "description": "Tek email'in tüm detaylarını al",
        "parameters": ["email_id (str)"],
        "examples": ["get_email_details('12345')"]
    },
    
    "bulk_email_details": {
        "function": "get_multiple_emails",
        "description": "Birden fazla email'in detaylarını toplu al", 
        "parameters": ["email_ids (List[str])"],
        "examples": ["get_multiple_emails(['123', '456', '789'])"]
    },
    
    "sender_analysis": {
        "function": "analyze_sender_frequency",
        "description": "En çok mail gönderen kişileri analiz et",
        "parameters": ["days (int)"],
        "examples": ["analyze_sender_frequency(30)"]
    },
    
    "unanswered_finder": {
        "function": "find_unanswered_emails", 
        "description": "Cevaplamadığın önemli mailleri bul",
        "parameters": ["days (int)"],
        "examples": ["find_unanswered_emails(7)"]
    },
    
    "spam_detector": {
        "function": "detect_spam_candidates",
        "description": "Spam olabilecek mailleri tespit et", 
        "parameters": ["limit (int)"],
        "examples": ["detect_spam_candidates(50)"]
    },
    
    "email_statistics": {
        "function": "generate_email_statistics",
        "description": "Kapsamlı email istatistikleri oluştur",
        "parameters": ["days (int)"], 
        "examples": ["generate_email_statistics(30)"]
    },
    
    "mark_read": {
        "function": "mark_as_read",
        "description": "Mailleri okundu olarak işaretle",
        "parameters": ["email_ids (List[str])"],
        "examples": ["mark_as_read(['123', '456'])"]
    },
    
    "delete_emails": {
        "function": "delete_emails", 
        "description": "Mailleri sil",
        "parameters": ["email_ids (List[str])"],
        "examples": ["delete_emails(['123', '456'])"]
    },
    
    "send_email": {
        "function": "send_email",
        "description": "Mail gönder",
        "parameters": ["to_email (str)", "subject (str)", "body (str)", "html_body (str, optional)"],
        "examples": ["send_email('john@example.com', 'Meeting', 'Hello John...')"]
    }
}