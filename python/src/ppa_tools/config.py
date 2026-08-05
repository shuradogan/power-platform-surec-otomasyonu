"""Ortam değişkenlerinden ayarları okur. `.env` dosyası varsa otomatik yüklenir."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

try:  # python-dotenv opsiyonel; testlerde gerekmez
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


def _env(ad: str, varsayilan: str = "") -> str:
    return os.environ.get(ad, varsayilan).strip()


@dataclass(frozen=True)
class Ayarlar:
    tenant_id: str = field(default_factory=lambda: _env("TENANT_ID"))
    client_id: str = field(default_factory=lambda: _env("CLIENT_ID"))
    client_secret: str = field(default_factory=lambda: _env("CLIENT_SECRET"))
    dataverse_url: str = field(default_factory=lambda: _env("DATAVERSE_URL").rstrip("/"))

    teams_webhook_url: str = field(default_factory=lambda: _env("TEAMS_WEBHOOK_URL"))

    iot_api_base: str = field(default_factory=lambda: _env("IOT_API_BASE").rstrip("/"))
    iot_api_token: str = field(default_factory=lambda: _env("IOT_API_TOKEN"))

    gemini_api_key: str = field(default_factory=lambda: _env("GEMINI_API_KEY"))
    gemini_model: str = field(default_factory=lambda: _env("GEMINI_MODEL", "gemini-2.5-flash"))

    google_service_account_json: str = field(default_factory=lambda: _env("GOOGLE_SERVICE_ACCOUNT_JSON"))
    google_sheets_id: str = field(default_factory=lambda: _env("GOOGLE_SHEETS_ID"))

    def dataverse_hazir(self) -> bool:
        return all([self.tenant_id, self.client_id, self.client_secret, self.dataverse_url])
