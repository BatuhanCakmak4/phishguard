"""Brands that are often impersonated, with the domains they really use.

Extend this table to protect more brands; nothing else has to change.
"""

from __future__ import annotations

BRANDS: dict[str, tuple[str, ...]] = {
    "paypal": ("paypal.com", "paypal.me", "paypalobjects.com"),
    "microsoft": (
        "microsoft.com",
        "microsoftonline.com",
        "live.com",
        "office.com",
        "outlook.com",
        "office365.com",
        "windows.com",
        "sharepoint.com",
        "azure.com",
        "msn.com",
        "aka.ms",
        "onmicrosoft.com",  # real Microsoft 365 tenant domain, also when abused
    ),
    "office365": ("office365.com", "office.com", "microsoft.com"),
    "outlook": ("outlook.com", "live.com", "microsoft.com"),
    "google": ("google.com", "gmail.com", "youtube.com", "goo.gl", "withgoogle.com", "googleapis.com"),
    "gmail": ("gmail.com", "google.com"),
    "apple": ("apple.com", "icloud.com", "me.com"),
    "icloud": ("icloud.com", "apple.com"),
    "amazon": (
        "amazon.com",
        "amazon.com.tr",
        "amazon.co.uk",
        "amazon.de",
        "amazon.fr",
        "amazonaws.com",
        "amazon.com.br",
        "amazon.es",
        "amazon.it",
        "amazon.co.jp",
        "amazon.in",
        "amazon.ca",
    ),
    "facebook": ("facebook.com", "fb.com", "meta.com", "facebookmail.com"),
    "instagram": ("instagram.com", "meta.com"),
    "whatsapp": ("whatsapp.com", "whatsapp.net"),
    "netflix": ("netflix.com",),
    "linkedin": ("linkedin.com", "lnkd.in"),
    "ebay": ("ebay.com", "ebay.co.uk", "ebay.de"),
    "dropbox": ("dropbox.com", "dropboxmail.com"),
    "docusign": ("docusign.com", "docusign.net"),
    "adobe": ("adobe.com",),
    "spotify": ("spotify.com",),
    "steam": ("steampowered.com", "steamcommunity.com"),
    "binance": ("binance.com",),
    "coinbase": ("coinbase.com",),
    "metamask": ("metamask.io",),
    "mastercard": ("mastercard.com",),
    "wellsfargo": ("wellsfargo.com",),
    "bankofamerica": ("bankofamerica.com",),
    "citibank": ("citibank.com", "citi.com"),
    "hsbc": ("hsbc.com", "hsbc.co.uk"),
    "santander": ("santander.com", "santander.com.br", "santander.co.uk"),
    "bradesco": ("bradesco.com.br", "bradesco.com"),
    "itau": ("itau.com.br",),
    "fedex": ("fedex.com",),
    "usps": ("usps.com",),
    "dhl": ("dhl.com", "dhl.de"),
    "garantibbva": ("garantibbva.com.tr",),
    "ziraatbank": ("ziraatbank.com.tr",),
    "akbank": ("akbank.com",),
    "isbank": ("isbank.com.tr",),
    "yapikredi": ("yapikredi.com.tr",),
    "vakifbank": ("vakifbank.com.tr",),
    "halkbank": ("halkbank.com.tr",),
    "trendyol": ("trendyol.com",),
    "hepsiburada": ("hepsiburada.com",),
    "turkcell": ("turkcell.com.tr",),
    "edevlet": ("turkiye.gov.tr",),
}

SHORTENERS = frozenset(
    "bit.ly tinyurl.com goo.gl t.co ow.ly is.gd buff.ly cutt.ly rebrand.ly shorturl.at rb.gy "
    "t.ly tiny.cc bl.ink s.id v.gd soo.gd adf.ly lnkd.in qrco.de shorte.st clck.ru u.to "
    "l.ead.me tr.ee urlz.fr surl.li".split()
)

# Zones with a high share of abuse. A weak signal: most sites on them are fine.
RISKY_TLDS = frozenset(
    "tk ml ga cf gq top xyz click link work rest fit buzz icu cam cyou sbs quest monster "
    "zip mov country stream download loan men bid win".split()
)
