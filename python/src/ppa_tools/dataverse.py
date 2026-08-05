"""Dataverse Web API için küçük istemci.

Uygulama kullanıcısı (client credentials) ile kimlik doğrular. Yalnızca projede
gereken işlemleri içerir: sorgu, oluşturma ve alternatif anahtarla upsert.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Iterable
from urllib.parse import quote

import requests

from ppa_tools.config import Ayarlar

log = logging.getLogger(__name__)

API_SURUM = "v9.2"


def anahtar_ifadesi(anahtarlar: dict[str, str]) -> str:
    """Alternatif anahtar ifadesi: ppa_anahtar='x' veya a='1',b='2'."""
    parcalar = []
    for ad, deger in anahtarlar.items():
        guvenli = str(deger).replace("'", "''")
        parcalar.append(f"{ad}='{quote(guvenli, safe='')}'")
    return ",".join(parcalar)


class DataverseClient:
    def __init__(self, ayarlar: Ayarlar, session: requests.Session | None = None):
        if not ayarlar.dataverse_hazir():
            raise ValueError("Dataverse ayarları eksik: TENANT_ID, CLIENT_ID, CLIENT_SECRET, DATAVERSE_URL")
        self.ayarlar = ayarlar
        self.temel = f"{ayarlar.dataverse_url}/api/data/{API_SURUM}"
        self.session = session or requests.Session()
        self._token: str | None = None
        self._token_bitis = 0.0

    # --- kimlik doğrulama -------------------------------------------------
    def _token_al(self) -> str:
        if self._token and time.time() < self._token_bitis - 60:
            return self._token
        import msal  # ağır import; yalnız gerçek bağlantıda

        app = msal.ConfidentialClientApplication(
            self.ayarlar.client_id,
            authority=f"https://login.microsoftonline.com/{self.ayarlar.tenant_id}",
            client_credential=self.ayarlar.client_secret,
        )
        sonuc = app.acquire_token_for_client(scopes=[f"{self.ayarlar.dataverse_url}/.default"])
        if "access_token" not in sonuc:
            raise RuntimeError(f"Token alınamadı: {sonuc.get('error_description', sonuc)}")
        self._token = sonuc["access_token"]
        self._token_bitis = time.time() + int(sonuc.get("expires_in", 3600))
        return self._token

    def _basliklar(self, ek: dict[str, str] | None = None) -> dict[str, str]:
        b = {
            "Authorization": f"Bearer {self._token_al()}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0",
        }
        if ek:
            b.update(ek)
        return b

    def _istek(self, yontem: str, url: str, headers: dict[str, str] | None = None, **kw: Any) -> requests.Response:
        for deneme in range(4):
            r = self.session.request(yontem, url, headers=self._basliklar(headers), timeout=30, **kw)
            # Dataverse servis koruma limitleri: 429 + Retry-After
            if r.status_code == 429 and deneme < 3:
                bekle = int(r.headers.get("Retry-After", "5"))
                log.warning("Dataverse 429, %s sn bekleniyor", bekle)
                time.sleep(bekle)
                continue
            r.raise_for_status()
            return r
        raise RuntimeError("Dataverse isteği tekrar denemelerine rağmen başarısız")

    # --- işlemler ---------------------------------------------------------
    def sorgu(self, varlik_kumesi: str, select: str | None = None, filtre: str | None = None,
              top: int | None = None) -> list[dict]:
        params = {}
        if select:
            params["$select"] = select
        if filtre:
            params["$filter"] = filtre
        if top:
            params["$top"] = str(top)
        url = f"{self.temel}/{varlik_kumesi}"
        sonuc: list[dict] = []
        while url:
            r = self._istek("GET", url, params=params, headers={"Prefer": "odata.maxpagesize=5000"})
            veri = r.json()
            sonuc.extend(veri.get("value", []))
            url = veri.get("@odata.nextLink")
            params = {}
        return sonuc

    def olustur(self, varlik_kumesi: str, veri: dict) -> str | None:
        r = self._istek("POST", f"{self.temel}/{varlik_kumesi}", json=veri)
        konum = r.headers.get("OData-EntityId", "")
        return konum[konum.rfind("(") + 1 : -1] if "(" in konum else None

    def upsert(self, varlik_kumesi: str, anahtarlar: dict[str, str], veri: dict) -> None:
        """Alternatif anahtara göre varsa güncelle, yoksa oluştur (idempotent)."""
        url = f"{self.temel}/{varlik_kumesi}({anahtar_ifadesi(anahtarlar)})"
        self._istek("PATCH", url, json=veri)

    def toplu_upsert(self, varlik_kumesi: str, anahtar_alani: str, satirlar: Iterable[dict]) -> int:
        adet = 0
        for satir in satirlar:
            veri = dict(satir)
            anahtar = veri.pop(anahtar_alani)
            self.upsert(varlik_kumesi, {anahtar_alani: anahtar}, veri)
            adet += 1
        return adet
