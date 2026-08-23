"""Robotaksi, PHY ve TÜBİTAK ekiplerindeki dağınık görev listelerini tek modele birleştirir.

Kaynaklar (ekipler farklı araç kullanıyordu):
    Robotaksi  → Google Sheets (\"Görev, Sorumlu, Bitiş, Durum\")
    PHY        → Microsoft Planner dışa aktarımı (\"Task ID, Task Name, Assigned To, Due date, Progress\")
    TÜBİTAK    → İş paketi Excel'i (\"İP No, Faaliyet, Sorumlu, Bitiş Tarihi, Durum (%)\")

Çıktı: Dataverse `ppa_gorev` (alternatif anahtar `ppa_kaynakid` ile idempotent upsert).
"""

from __future__ import annotations

import csv
import hashlib
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Callable, Iterable

from ppa_tools.rehber import Rehber, normalize

DURUMLAR = ["Yapılacak", "Devam Ediyor", "Engellendi", "Tamamlandı"]
EKIPLER = ["Robotaksi", "PHY", "TÜBİTAK", "Ortak"]
KAYNAKLAR = ["Manuel", "Toplantı Notu", "Planner", "Google Sheets", "Excel"]
SECENEK_TABANI = 612000000


@dataclass(frozen=True)
class Gorev:
    baslik: str
    ekip: str
    kaynak: str
    kaynak_id: str
    sorumlu: str = ""          # kaynaktaki ham isim
    sorumlu_eposta: str = ""   # rehberden çözülen
    son_tarih: date | None = None
    durum: str = "Yapılacak"
    karar: bool = False


# --- yardımcılar ----------------------------------------------------------

def tarih_coz(deger: str | None) -> date | None:
    d = (deger or "").strip()
    if not d:
        return None
    for bicim in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d.%m.%y", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(d[:19], bicim).date()
        except ValueError:
            continue
    return None


def durum_coz(deger: str | None) -> str:
    d = normalize(deger or "")
    if d.endswith("%") or d.replace("%", "").strip().isdigit():
        yuzde = int(d.replace("%", "").strip() or 0)
        return "Tamamlandı" if yuzde >= 100 else "Devam Ediyor" if yuzde > 0 else "Yapılacak"
    eslesme = {
        "tamamlandi": "Tamamlandı", "bitti": "Tamamlandı", "completed": "Tamamlandı", "done": "Tamamlandı",
        "devam ediyor": "Devam Ediyor", "devam": "Devam Ediyor", "in progress": "Devam Ediyor",
        "engellendi": "Engellendi", "bloke": "Engellendi", "blocked": "Engellendi", "bekliyor": "Engellendi",
        "yapilacak": "Yapılacak", "not started": "Yapılacak", "baslanmadi": "Yapılacak", "": "Yapılacak",
    }
    return eslesme.get(d, "Yapılacak")


def kararli_id(*parcalar: str) -> str:
    return hashlib.sha1("|".join(parcalar).encode()).hexdigest()[:16]


def _csv(yol: str | Path) -> list[dict]:
    with Path(yol).open(encoding="utf-8-sig") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


# --- kaynak adaptörleri ---------------------------------------------------

def robotaksi_sheets(satirlar: Iterable[dict]) -> list[Gorev]:
    return [
        Gorev(r["Görev"], "Robotaksi", "Google Sheets", f"gs:{r.get('Satır') or kararli_id(r['Görev'])}",
              r.get("Sorumlu", ""), son_tarih=tarih_coz(r.get("Bitiş")), durum=durum_coz(r.get("Durum")))
        for r in satirlar if r.get("Görev")
    ]


def phy_planner(satirlar: Iterable[dict]) -> list[Gorev]:
    gorevler = []
    for r in satirlar:
        if not r.get("Task Name"):
            continue
        # Planner'da birden fazla atanan ';' ile gelir; ilk kişi sorumlu kabul edilir
        sorumlu = (r.get("Assigned To") or "").split(";")[0].strip()
        gorevler.append(Gorev(r["Task Name"], "PHY", "Planner", f"planner:{r['Task ID']}", sorumlu,
                              son_tarih=tarih_coz(r.get("Due date")), durum=durum_coz(r.get("Progress"))))
    return gorevler


def tubitak_excel(satirlar: Iterable[dict]) -> list[Gorev]:
    return [
        Gorev(f"{r['İP No']} {r['Faaliyet']}".strip(), "TÜBİTAK", "Excel", f"xlsx:{r['İP No']}",
              r.get("Sorumlu", ""), son_tarih=tarih_coz(r.get("Bitiş Tarihi")),
              durum=durum_coz(r.get("Durum (%)")))
        for r in satirlar if r.get("Faaliyet")
    ]


ADAPTORLER: dict[str, Callable[[Iterable[dict]], list[Gorev]]] = {
    "robotaksi": robotaksi_sheets,
    "phy": phy_planner,
    "tubitak": tubitak_excel,
}


# --- birleştirme ----------------------------------------------------------

def sorumlulari_coz(gorevler: Iterable[Gorev], rehber: Rehber) -> list[Gorev]:
    sonuc = []
    for g in gorevler:
        k = rehber.bul(g.sorumlu)
        sonuc.append(replace(g, sorumlu_eposta=k.eposta if k else ""))
    return sonuc


def benzer(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


def tekillestir(gorevler: list[Gorev], esik: float = 0.88) -> tuple[list[Gorev], list[tuple[Gorev, Gorev]]]:
    """Aynı sorumluya ait, başlığı çok benzer görevleri tek kayda indirir.

    Birden fazla ekibin aynı işi kendi listesine yazdığı durumda (ör. ortak test sahası
    rezervasyonu) görev `Ortak` ekibe taşınır; en ileri durum ve en erken son tarih korunur.
    """
    tutulan: list[Gorev] = []
    birlesen: list[tuple[Gorev, Gorev]] = []
    for g in sorted(gorevler, key=lambda x: (x.kaynak, x.kaynak_id)):
        eslesen = next(
            (i for i, t in enumerate(tutulan)
             if t.sorumlu_eposta and t.sorumlu_eposta == g.sorumlu_eposta and benzer(t.baslik, g.baslik) >= esik),
            None,
        )
        if eslesen is None:
            tutulan.append(g)
            continue
        t = tutulan[eslesen]
        tarihler = [d for d in (t.son_tarih, g.son_tarih) if d]
        tutulan[eslesen] = replace(
            t,
            ekip=t.ekip if t.ekip == g.ekip else "Ortak",
            durum=max(t.durum, g.durum, key=DURUMLAR.index),
            son_tarih=min(tarihler) if tarihler else None,
        )
        birlesen.append((t, g))
    return tutulan, birlesen


def kullanici_haritasi(client) -> dict[str, str]:
    """Dataverse kullanıcıları: e-posta (küçük harf) -> systemuserid."""
    return {
        (u.get("internalemailaddress") or "").lower(): u["systemuserid"]
        for u in client.sorgu("systemusers", select="systemuserid,internalemailaddress", filtre="isdisabled eq false")
        if u.get("internalemailaddress")
    }


def dataverse_satiri(g: Gorev, kullanicilar: dict[str, str] | None = None) -> dict:
    s = {
        "ppa_kaynakid": g.kaynak_id,
        "ppa_baslik": g.baslik[:300],
        "ppa_ekip": SECENEK_TABANI + EKIPLER.index(g.ekip),
        "ppa_kaynak": SECENEK_TABANI + KAYNAKLAR.index(g.kaynak),
        "ppa_durum": SECENEK_TABANI + DURUMLAR.index(g.durum),
        "ppa_sontarih": g.son_tarih.isoformat() if g.son_tarih else None,
        "ppa_sorumlueposta": g.sorumlu_eposta or None,
        "ppa_karar": g.karar,
    }
    kullanici_id = (kullanicilar or {}).get(g.sorumlu_eposta.lower())
    if kullanici_id:  # lisanslı kullanıcıysa lookup; değilse yalnız e-posta tutulur
        s["ppa_Sorumlu@odata.bind"] = f"/systemusers({kullanici_id})"
    return s


def csv_yaz(gorevler: Iterable[Gorev], yol: str | Path) -> None:
    gorevler = list(gorevler)
    with Path(yol).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(asdict(gorevler[0]).keys()) if gorevler else ["bos"])
        w.writeheader()
        for g in gorevler:
            w.writerow(asdict(g))


def add_cli(alt) -> None:
    p = alt.add_parser("gorev-birlestir", help="Robotaksi/PHY/TÜBİTAK görev listelerini birleştirir")
    p.add_argument("--robotaksi", help="Google Sheets CSV dışa aktarımı")
    p.add_argument("--phy", help="Planner dışa aktarımı (CSV)")
    p.add_argument("--tubitak", help="İş paketi tablosu (CSV)")
    p.add_argument("--rehber", default="config/kisiler.csv")
    p.add_argument("--cikti", default="output/gorevler.csv")
    p.add_argument("--dataverse", action="store_true")

    def calistir(a) -> int:
        tum: list[Gorev] = []
        for ad, adaptor in ADAPTORLER.items():
            yol = getattr(a, ad)
            if yol:
                tum.extend(adaptor(_csv(yol)))
        tum = sorumlulari_coz(tum, Rehber.csvden(a.rehber))
        gorevler, birlesen = tekillestir(tum)
        Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
        csv_yaz(gorevler, a.cikti)

        cozulemeyen = [g for g in gorevler if g.sorumlu and not g.sorumlu_eposta]
        print(f"{len(tum)} kaynak görev → {len(gorevler)} tekil görev ({len(birlesen)} birleştirme) → {a.cikti}")
        for g in cozulemeyen:
            print(f"  ! sorumlu çözülemedi: '{g.sorumlu}' ({g.ekip}: {g.baslik[:50]})")
        if a.dataverse:
            from ppa_tools.config import Ayarlar
            from ppa_tools.dataverse import DataverseClient

            client = DataverseClient(Ayarlar())
            kullanicilar = kullanici_haritasi(client)
            adet = client.toplu_upsert("ppa_gorevs", "ppa_kaynakid",
                                       (dataverse_satiri(g, kullanicilar) for g in gorevler))
            print(f"Dataverse: {adet} görev yazıldı")
        return 0

    p.set_defaults(func=calistir)
