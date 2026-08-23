"""Toplantı notlarından Gemini ile karar ve aksiyon maddelerini çıkarır, otomatik dağıtır.

    notlar.md ──► Gemini (JSON şema) ──► doğrulama ──┬─► Dataverse ppa_gorev (upsert)
                                                     ├─► Google Sheets "Aksiyonlar"
                                                     └─► Teams kartı (sorumlular etiketli)

Doğrulama adımı LLM çıktısına körü körüne güvenmemek için var:
  - `kaynak_cumle` notta geçmiyorsa madde \"dogrulama_gerekli\" işaretlenir (uydurma riski)
  - sorumlu rehberde yoksa veya tarih geçersizse yine işaretlenir
  - işaretli maddeler Dataverse'e yazılır ama Teams kartında ayrıca listelenir
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from importlib import resources
from pathlib import Path
from typing import Protocol

from ppa_tools import teams
from ppa_tools.rehber import Rehber, normalize
from ppa_tools.sheets import SatirYazici
from ppa_tools.task_merge import Gorev, dataverse_satiri, kararli_id

GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

YANIT_SEMASI = {
    "type": "OBJECT",
    "properties": {
        "kararlar": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "metin": {"type": "STRING"},
                    "kaynak_cumle": {"type": "STRING"},
                },
                "required": ["metin", "kaynak_cumle"],
            },
        },
        "aksiyonlar": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "baslik": {"type": "STRING"},
                    "sorumlu": {"type": "STRING", "nullable": True},
                    "son_tarih": {"type": "STRING", "nullable": True},
                    "oncelik": {"type": "STRING", "enum": ["Normal", "Yüksek"]},
                    "kaynak_cumle": {"type": "STRING"},
                },
                "required": ["baslik", "kaynak_cumle"],
            },
        },
    },
    "required": ["kararlar", "aksiyonlar"],
}


class LLM(Protocol):
    def json_uret(self, istem: str, sema: dict) -> dict: ...


class GeminiLLM:
    def __init__(self, api_anahtari: str, model: str = "gemini-2.5-flash"):
        from google import genai  # pip install google-genai

        self._client = genai.Client(api_key=api_anahtari)
        self.model = model

    def json_uret(self, istem: str, sema: dict) -> dict:
        from google.genai import types

        yanit = self._client.models.generate_content(
            model=self.model,
            contents=istem,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
                response_schema=sema,
            ),
        )
        return json.loads(yanit.text)


@dataclass
class Madde:
    tur: str  # "karar" | "aksiyon"
    baslik: str
    kaynak_cumle: str
    sorumlu: str = ""
    sorumlu_eposta: str = ""
    son_tarih: date | None = None
    oncelik: str = "Normal"
    uyarilar: list[str] = field(default_factory=list)

    @property
    def dogrulama_gerekli(self) -> bool:
        return bool(self.uyarilar)


@dataclass
class ToplantiSonucu:
    baslik: str
    tarih: date
    ekip: str
    kararlar: list[Madde]
    aksiyonlar: list[Madde]

    @property
    def kimlik(self) -> str:
        return kararli_id(self.ekip, self.baslik, self.tarih.isoformat())


# --- istem ve doğrulama ---------------------------------------------------

def istem_olustur(notlar: str, tarih: date, ekip: str) -> str:
    sablon = (resources.files("ppa_tools") / "prompts" / "toplanti_analizi.md").read_text(encoding="utf-8")
    degerler = {
        "{toplanti_tarihi}": tarih.isoformat(),
        "{toplanti_gunu}": GUNLER[tarih.weekday()],
        "{ekip}": ekip,
        "{notlar}": notlar.strip(),
    }
    for anahtar, deger in degerler.items():
        sablon = sablon.replace(anahtar, deger)
    return sablon


def notta_geciyor_mu(cumle: str, notlar: str, esik: float = 0.85) -> bool:
    c, n = normalize(cumle), normalize(notlar)
    if not c:
        return False
    if c in n:
        return True
    # küçük biçim farklarına tolerans: aynı uzunluktaki pencerelerle kaba eşleşme
    adim = max(1, len(c) // 4)
    return any(
        SequenceMatcher(None, c, n[i : i + len(c)]).ratio() >= esik
        for i in range(0, max(1, len(n) - len(c) + 1), adim)
    )


def _tarih(deger: str | None, toplanti: date) -> tuple[date | None, str | None]:
    if not deger:
        return None, None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", deger.strip()):
        return None, f"tarih biçimi geçersiz: {deger}"
    try:
        d = date.fromisoformat(deger.strip())
    except ValueError:
        return None, f"tarih geçersiz: {deger}"
    if d < toplanti:
        return d, "son tarih toplantı tarihinden önce"
    return d, None


def dogrula(ham: dict, notlar: str, tarih: date, ekip: str, baslik: str, rehber: Rehber) -> ToplantiSonucu:
    kararlar = []
    for k in ham.get("kararlar", []):
        m = Madde("karar", k.get("metin", "").strip(), k.get("kaynak_cumle", ""))
        if not notta_geciyor_mu(m.kaynak_cumle, notlar):
            m.uyarilar.append("kaynak cümle notta bulunamadı")
        if m.baslik:
            kararlar.append(m)

    aksiyonlar = []
    for a in ham.get("aksiyonlar", []):
        m = Madde("aksiyon", (a.get("baslik") or "").strip(), a.get("kaynak_cumle", ""),
                  sorumlu=(a.get("sorumlu") or "").strip(), oncelik=a.get("oncelik") or "Normal")
        if not m.baslik:
            continue
        if not notta_geciyor_mu(m.kaynak_cumle, notlar):
            m.uyarilar.append("kaynak cümle notta bulunamadı")
        kisi = rehber.bul(m.sorumlu)
        if kisi:
            m.sorumlu_eposta = kisi.eposta
        else:
            m.uyarilar.append("sorumlu yok" if not m.sorumlu else f"sorumlu rehberde yok: {m.sorumlu}")
        m.son_tarih, uyari = _tarih(a.get("son_tarih"), tarih)
        if uyari:
            m.uyarilar.append(uyari)
        aksiyonlar.append(m)

    return ToplantiSonucu(baslik, tarih, ekip, kararlar, aksiyonlar)


def analiz_et(notlar: str, tarih: date, ekip: str, baslik: str, llm: LLM, rehber: Rehber) -> ToplantiSonucu:
    ham = llm.json_uret(istem_olustur(notlar, tarih, ekip), YANIT_SEMASI)
    return dogrula(ham, notlar, tarih, ekip, baslik, rehber)


# --- dağıtım ---------------------------------------------------------------

def gorevlere_donustur(s: ToplantiSonucu) -> list[Gorev]:
    gorevler = []
    for m in s.aksiyonlar + s.kararlar:
        gorevler.append(Gorev(
            baslik=m.baslik,
            ekip=s.ekip,
            kaynak="Toplantı Notu",
            kaynak_id=f"toplanti:{s.kimlik}:{kararli_id(m.tur, normalize(m.baslik))}",
            sorumlu=m.sorumlu,
            sorumlu_eposta=m.sorumlu_eposta,
            son_tarih=m.son_tarih,
            durum="Tamamlandı" if m.tur == "karar" else "Yapılacak",
            karar=m.tur == "karar",
        ))
    return gorevler


def sheets_satirlari(s: ToplantiSonucu) -> list[list]:
    return [
        [s.tarih.isoformat(), s.ekip, s.baslik, m.tur, m.baslik, m.sorumlu_eposta or m.sorumlu,
         m.son_tarih.isoformat() if m.son_tarih else "", m.oncelik, "; ".join(m.uyarilar)]
        for m in s.kararlar + s.aksiyonlar
    ]


def teams_karti(s: ToplantiSonucu) -> dict:
    govde: list[dict] = [
        {"type": "TextBlock", "text": f"📝 {s.baslik}", "weight": "Bolder", "size": "Medium", "wrap": True},
        {"type": "TextBlock", "text": f"{s.ekip} · {s.tarih:%d.%m.%Y}", "isSubtle": True, "spacing": "None"},
    ]
    if s.kararlar:
        govde.append({"type": "TextBlock", "text": "Kararlar", "weight": "Bolder", "spacing": "Medium"})
        govde += [{"type": "TextBlock", "text": f"✔ {k.baslik}", "wrap": True, "spacing": "Small"} for k in s.kararlar]

    varliklar = []
    if s.aksiyonlar:
        govde.append({"type": "TextBlock", "text": "Aksiyonlar", "weight": "Bolder", "spacing": "Medium"})
        for a in s.aksiyonlar:
            if a.sorumlu_eposta:
                etiket, varlik = teams.bahsetme(a.sorumlu_eposta, a.sorumlu or a.sorumlu_eposta)
                varliklar.append(varlik)
            else:
                etiket = a.sorumlu or "atanmamış"
            tarih = f" · {a.son_tarih:%d.%m}" if a.son_tarih else ""
            isaret = " ⚠️" if a.dogrulama_gerekli else ""
            govde.append({"type": "TextBlock", "wrap": True, "spacing": "Small",
                          "text": f"• {a.baslik} — {etiket}{tarih}{isaret}"})

    kontrol = [m for m in s.kararlar + s.aksiyonlar if m.dogrulama_gerekli]
    if kontrol:
        govde.append({"type": "TextBlock", "text": f"⚠️ {len(kontrol)} madde kontrol bekliyor (sorumlu/tarih/kaynak)",
                      "color": "Warning", "wrap": True, "spacing": "Medium"})

    kart = {"type": "AdaptiveCard", "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": teams.KART_SURUMU, "body": govde}
    if varliklar:
        kart["msteams"] = {"entities": varliklar}
    return kart


def dagit(s: ToplantiSonucu, sayfa: SatirYazici | None = None, dataverse=None, kullanicilar=None,
          webhook_url: str = "", session=None) -> dict[str, int]:
    ozet = {"sheets": 0, "dataverse": 0, "teams": 0}
    if sayfa is not None:
        satirlar = sheets_satirlari(s)
        sayfa.ekle("Aksiyonlar", satirlar)
        ozet["sheets"] = len(satirlar)
    if dataverse is not None:
        ozet["dataverse"] = dataverse.toplu_upsert(
            "ppa_gorevs", "ppa_kaynakid", (dataverse_satiri(g, kullanicilar) for g in gorevlere_donustur(s)))
    if webhook_url:
        teams.gonder(webhook_url, teams_karti(s), session=session)
        ozet["teams"] = 1
    return ozet


def add_cli(alt) -> None:
    p = alt.add_parser("toplanti", help="Toplantı notundan karar/aksiyon çıkarır ve dağıtır (Gemini)")
    p.add_argument("notlar", help="Not dosyası (.md / .txt)")
    p.add_argument("--tarih", required=True, help="Toplantı tarihi YYYY-AA-GG")
    p.add_argument("--ekip", required=True, choices=["Robotaksi", "PHY", "TÜBİTAK", "Ortak"])
    p.add_argument("--baslik", help="Varsayılan: dosya adı")
    p.add_argument("--rehber", default="config/kisiler.csv")
    p.add_argument("--dagit", action="store_true", help="Sheets + Dataverse + Teams'e gönder (yoksa yalnız JSON yazdır)")

    def calistir(a) -> int:
        from ppa_tools.config import Ayarlar

        ayarlar = Ayarlar()
        yol = Path(a.notlar)
        notlar = yol.read_text(encoding="utf-8")
        tarih = date.fromisoformat(a.tarih)
        sonuc = analiz_et(notlar, tarih, a.ekip, a.baslik or yol.stem, GeminiLLM(ayarlar.gemini_api_key,
                          ayarlar.gemini_model), Rehber.csvden(a.rehber))

        print(json.dumps({
            "kararlar": [{"metin": k.baslik, "uyarilar": k.uyarilar} for k in sonuc.kararlar],
            "aksiyonlar": [{"baslik": m.baslik, "sorumlu": m.sorumlu_eposta or m.sorumlu,
                            "son_tarih": m.son_tarih.isoformat() if m.son_tarih else None,
                            "oncelik": m.oncelik, "uyarilar": m.uyarilar} for m in sonuc.aksiyonlar],
        }, ensure_ascii=False, indent=2))

        if a.dagit:
            from ppa_tools.dataverse import DataverseClient
            from ppa_tools.sheets import GoogleSheets
            from ppa_tools.task_merge import kullanici_haritasi

            dv = DataverseClient(ayarlar) if ayarlar.dataverse_hazir() else None
            sayfa = (GoogleSheets(ayarlar.google_service_account_json, ayarlar.google_sheets_id)
                     if ayarlar.google_sheets_id else None)
            ozet = dagit(sonuc, sayfa, dv, kullanici_haritasi(dv) if dv else None, ayarlar.teams_webhook_url)
            print(f"Dağıtıldı: {ozet}")
        return 0

    p.set_defaults(func=calistir)
