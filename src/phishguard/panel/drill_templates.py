"""The practice emails and the page behind their link.

The texts are fixed on purpose: senders are invented, no real brand appears, and nothing asks for a
password or any other data. The page has no input field.
"""

from __future__ import annotations

from dataclasses import dataclass
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import format_datetime, localtime, make_msgid
from html import escape


@dataclass(frozen=True)
class Template:
    title: str  # shown in the panel
    sender: str
    mailbox: str
    subject: str
    paragraphs: tuple[str, ...]
    link: str
    signs: tuple[str, ...]


TEMPLATES = {
    "parcel": Template(
        title="Teslim edilemeyen paket",
        sender="Kargo Takip",
        mailbox="bildirim",
        subject="Paketiniz teslim edilemedi",
        paragraphs=(
            "Merhaba,",
            "Kuryemiz bugün adresinize geldi ancak paketinizi teslim edemedi.",
            "Yeni teslimat günü 24 saat içinde seçilmezse paketiniz göndericiye iade edilecektir.",
        ),
        link="Teslimat günü seç",
        signs=(
            "24 saat süre vererek acele ettiriyor.",
            "Kargo firmasının adı, takip numarası ve göndericisi yazmıyor.",
            "Adınızla değil, yalnızca “Merhaba” diye sesleniyor.",
        ),
    ),
    "password": Template(
        title="Süresi dolan parola",
        sender="Posta Kutusu Servisi",
        mailbox="destek",
        subject="Parolanızın süresi bugün doluyor",
        paragraphs=(
            "Sayın kullanıcı,",
            "E-posta hesabınızın parolasının süresi bugün 18:00'de dolacaktır.",
            "Hesabınızın kapanmaması için şimdiki parolanızı kullanmaya devam etmek istediğinizi onaylayın.",
        ),
        link="Parolamı koru",
        signs=(
            "Aynı gün içinde hesabınızın kapanacağını söyleyerek korkutuyor.",
            "Parolayla ilgili bir işi e-postadaki bağlantıdan yaptırmak istiyor.",
            "“Sayın kullanıcı” diyor, adınızı bilmiyor.",
        ),
    ),
    "invoice": Template(
        title="Ödenmemiş fatura",
        sender="Tahsilat Birimi",
        mailbox="fatura",
        subject="Son hatırlatma: ödenmemiş faturanız var",
        paragraphs=(
            "Merhaba,",
            "Şirketiniz adına düzenlenen faturanın ödemesi bize ulaşmadı.",
            "Yasal takip başlatılmaması için faturayı bugün inceleyip onaylamanızı rica ederiz.",
        ),
        link="Faturayı görüntüle",
        signs=(
            "Yasal takiple tehdit ediyor ve aynı gün işlem istiyor.",
            "Faturayı kimin kestiği, tutarı ve numarası yazmıyor.",
            "Beklemediğiniz bir ödeme için geliyor.",
        ),
    ),
    "document": Template(
        title="Paylaşılan belge",
        sender="Belge Paylaşımı",
        mailbox="paylasim",
        subject="Sizinle bir belge paylaşıldı",
        paragraphs=(
            "Merhaba,",
            "Bir çalışma arkadaşınız sizinle “Yeni dönem planı” adlı belgeyi paylaştı.",
            "Belgeye erişim bugün sona erecek.",
        ),
        link="Belgeyi aç",
        signs=(
            "Belgeyi kimin paylaştığını yazmıyor.",
            "Erişimin bugün biteceğini söyleyerek acele ettiriyor.",
            "Merak uyandıran bir belge adı kullanıyor.",
        ),
    ),
}


def address(template: Template, domain: str) -> str:
    return f"{template.mailbox}@{domain}"


def message(key: str, domain: str, recipient: str, url: str, drill: str, test: bool = False) -> EmailMessage:
    template = TEMPLATES[key]
    mail = EmailMessage()
    mail["From"] = Address(template.sender, addr_spec=address(template, domain))
    mail["To"] = recipient
    mail["Subject"] = f"[Deneme] {template.subject}" if test else template.subject
    mail["Date"] = format_datetime(localtime())
    mail["Message-ID"] = make_msgid(domain=domain)
    mail["Auto-Submitted"] = "auto-generated"  # keeps out-of-office answers away
    mail["X-PhishGuard-Drill"] = drill  # lets the mail administrator recognise drills
    mail.set_content("\n\n".join((*template.paragraphs, f"{template.link}: {url}", template.sender)))
    body = "".join(f"<p>{escape(p)}</p>" for p in template.paragraphs)
    mail.add_alternative(
        f'<!doctype html><html lang="tr"><body style="font-family:sans-serif;font-size:15px;line-height:1.5">'
        f'{body}<p><a href="{escape(url)}">{escape(template.link)}</a></p><p>{escape(template.sender)}</p>'
        "</body></html>",
        subtype="html",
    )
    return mail


_ALWAYS = (
    "Gönderen adresinin tamamını okuyun, yalnızca görünen ada güvenmeyin.",
    "Bağlantıya tıklamadan önce üzerine gelip gerçek adresine bakın.",
    "Emin değilseniz e-postadaki bağlantıyı kullanmayın, siteyi kendiniz açın veya kişiyi arayın.",
)


def page(key: str | None, days: int) -> str:
    """The page behind a drill link. It asks for nothing."""

    def items(texts: tuple[str, ...]) -> str:
        return "".join(f"<li>{escape(text)}</li>" for text in texts)

    template = TEMPLATES.get(key or "")
    signs = (
        f"<section><h2>Bu e-postadaki işaretler</h2><p class=quote>“{escape(template.subject)}”</p>"
        f"<ul>{items(template.signs)}</ul></section>"
        if template
        else ""
    )
    return (
        '<!doctype html><html lang="tr"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex"><title>Bu bir tatbikattı</title>'
        '<link rel="icon" href="/static/icon.svg"><link rel="stylesheet" href="/static/drill-page.css">'
        '<script type="module" src="/static/drill-page.js"></script></head><body><main>'
        '<img src="/static/icon.svg" width="44" height="44" alt="">'
        "<h1>Bu bir tatbikattı</h1>"
        "<p class=lead>Açtığınız bağlantı, şirketinizin gönderdiği zararsız bir alıştırma e-postasındaydı. "
        "Sizden hiçbir bilgi alınmadı, bilgisayarınıza bir şey yüklenmedi.</p>"
        f"{signs}<section><h2>Bir dahaki sefere</h2><ul>{items(_ALWAYS)}</ul></section>"
        "<section><h2>Şüphelendiğinizde</h2><p>E-postayı açıp PhishGuard'daki <b>Bilgi işleme bildir</b> "
        "düğmesine basın. Yanılmış olmanız sorun değil.</p></section>"
        "<p class=small>Bu bağlantının açıldığı şirketinizin paneline kaydedilir. Tatbikat sonuçlarındaki "
        f"adresler {days} gün sonra silinir, yalnızca toplam sayılar kalır.</p></main></body></html>"
    )
