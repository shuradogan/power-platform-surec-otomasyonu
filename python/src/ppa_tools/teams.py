"""Teams'e Adaptive Card gönderimi (Workflows uygulaması webhook'u).

Eski Office 365 bağlayıcı webhook'ları yerine Teams *Workflows* → \"Post to a channel when a
webhook request is received\" şablonuyla oluşturulan URL kullanılır.
"""

from __future__ import annotations

from typing import Any

KART_SURUMU = "1.5"


def mesaj(kart: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "message",
        "attachments": [{"contentType": "application/vnd.microsoft.card.adaptive", "content": kart}],
    }


def bahsetme(eposta: str, ad: str) -> tuple[str, dict]:
    """Kart metninde kullanılacak etiket ve msteams entity'si."""
    etiket = f"<at>{ad}</at>"
    return etiket, {"type": "mention", "text": etiket, "mentioned": {"id": eposta, "name": ad}}


def gonder(webhook_url: str, kart: dict[str, Any], session=None) -> None:
    if not webhook_url:
        raise ValueError("TEAMS_WEBHOOK_URL tanımlı değil")
    import requests

    s = session or requests.Session()
    r = s.post(webhook_url, json=mesaj(kart), timeout=30)
    r.raise_for_status()
