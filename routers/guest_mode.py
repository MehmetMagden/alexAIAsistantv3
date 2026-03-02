# File: app/routers/guest_mode.py

from fastapi import APIRouter
from pydantic import BaseModel

# Misafir modu için özel istek ve yanıt modelleri tanımlayalım
class GuestRequest(BaseModel):
    prompt: str

class GuestResponse(BaseModel):
    message: str
    example_code: str
    explanation: str

# APIRouter nesnesi oluşturuyoruz.
# prefix: Bu router'daki tüm endpoint'lerin başına "/guest" eklenecek.
# tags: OpenAPI (Swagger) dokümantasyonunda gruplama için kullanılır.
router = APIRouter(
    prefix="/guest",
    tags=["Guest Mode"],
)

@router.post("/process", response_model=GuestResponse)
async def process_guest_request(request: GuestRequest):
    """
    Misafir Modu'ndaki istekleri karşılar.
    Bu mod, herhangi bir kod çalıştırmaz veya gerçek API'lere bağlanmaz.
    Yalnızca Alex'in yeteneklerini göstermek için simüle edilmiş bir yanıt sunar.
    """
    prompt_lower = request.prompt.lower()

    # Kullanıcının girdisine göre önceden hazırlanmış bir senaryo döndürelim
    if "analiz et" in prompt_lower or "maillerimi" in prompt_lower:
        return GuestResponse(
            message="Misafir Modunda, Alex'in yeteneklerini göstermek için size bir örnek sunuyorum.",
            example_code="""# Alex, isteğinizi yerine getirmek için bu kodu üretirdi:
from gmail_api import search_emails, get_email_content
from collections import Counter

# Son 3 aydaki e-postaları bul
emails = search_emails(query="in:inbox after:2025-11-27")

# Gönderenleri say
senders = [get_email_content(email.id).sender for email in emails]
sender_counts = Counter(senders)

print("En Çok Mail Gönderenler:")
for sender, count in sender_counts.most_common(5):
    print(f"- {sender}: {count} mail")
""",
            explanation="Bu kod, son 3 aydaki e-postalarınızı tarar ve en çok e-posta gönderenleri sayar. Gerçek modda, bu kod güvenli bir ortamda çalıştırılır ve sonuç size raporlanır."
        )
    
    # Diğer tüm girdiler için varsayılan bir karşılama mesajı
    return GuestResponse(
        message="Alex AI'a hoş geldiniz! Şu an Misafir Modu'ndasınız.",
        example_code="# Bana 'son 3 aydaki maillerimi analiz et' gibi bir komut verebilirsin.",
        explanation="Misafir Modu, Alex'in neler yapabileceğini gösteren bir demondur. Tam işlevsellik için lütfen giriş yapın."
    )