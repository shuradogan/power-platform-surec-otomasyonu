"""Demo ve test için SENTETİK veri üretir.

Üretilen veriler gerçek saha ölçümü değildir. Maden Güvenlik IoT ağ geçidinin
dışa aktarım formatını taklit eder; arızalardan önce titreşim/sıcaklık yükselir,
arıza süresince ekipman `calisma=0` raporlar. Aynı olaylar Power App'ten girilmiş
bakım kayıtları olarak da yazılır.
"""

from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ppa_tools.ot_ingest import SensorOlcum, csv_yaz

EKIPMANLAR: list[dict] = [
    {"kod": "KNV-01", "ad": "Ana Konveyör", "lokasyon": "Galeri-1", "tip": "Konveyör", "kritiklik": "Kritik",
     "sensor": "MG-IOT-1001", "mtbf_saat": 90, "planli_gunluk_saat": 24},
    {"kod": "KNV-02", "ad": "Tali Konveyör", "lokasyon": "Galeri-2", "tip": "Konveyör", "kritiklik": "Yüksek",
     "sensor": "MG-IOT-1002", "mtbf_saat": 140, "planli_gunluk_saat": 16},
    {"kod": "PMP-01", "ad": "Drenaj Pompası", "lokasyon": "Kuyu Dibi", "tip": "Pompa", "kritiklik": "Kritik",
     "sensor": "MG-IOT-2001", "mtbf_saat": 200, "planli_gunluk_saat": 24},
    {"kod": "FAN-01", "ad": "Ana Havalandırma Fanı", "lokasyon": "Yüzey", "tip": "Fan", "kritiklik": "Kritik",
     "sensor": "MG-IOT-3001", "mtbf_saat": 260, "planli_gunluk_saat": 24},
    {"kod": "KMP-01", "ad": "Hava Kompresörü", "lokasyon": "Yüzey", "tip": "Kompresör", "kritiklik": "Orta",
     "sensor": "MG-IOT-4001", "mtbf_saat": 120, "planli_gunluk_saat": 16},
    {"kod": "KRC-01", "ad": "Çeneli Kırıcı", "lokasyon": "Hazırlama", "tip": "Kırıcı", "kritiklik": "Yüksek",
     "sensor": "MG-IOT-5001", "mtbf_saat": 110, "planli_gunluk_saat": 16},
]

ARIZA_ACIKLAMALARI = {
    "Konveyör": ["Bant kayması", "Tambur rulman sesi", "Bant yırtığı", "Gergi tertibatı arızası"],
    "Pompa": ["Salmastra kaçağı", "Kavitasyon sesi", "Motor aşırı akım", "Çekvalf arızası"],
    "Fan": ["Kanat dengesizliği", "Yatak sıcaklığı yüksek", "Kayış kopması"],
    "Kompresör": ["Basınç düşük", "Yağ kaçağı", "Emniyet valfi attı"],
    "Kırıcı": ["Çene plakası aşınması", "Volan kaması", "Hidrolik kaçak"],
}


@dataclass
class Olay:
    ekipman_kodu: str
    tur: str  # Arıza | Planlı Bakım
    baslangic: datetime
    bitis: datetime
    aciklama: str


def _olaylari_uret(e: dict, baslangic: datetime, bitis: datetime, rnd: random.Random) -> list[Olay]:
    olaylar: list[Olay] = []
    t = baslangic + timedelta(hours=rnd.expovariate(1 / e["mtbf_saat"]))
    while t < bitis:
        sure_dk = max(20.0, min(480.0, rnd.lognormvariate(math.log(90), 0.6)))
        son = t + timedelta(minutes=round(sure_dk))
        olaylar.append(Olay(e["kod"], "Arıza", t.replace(second=0, microsecond=0),
                            son.replace(second=0, microsecond=0),
                            rnd.choice(ARIZA_ACIKLAMALARI[e["tip"]])))
        t = son + timedelta(hours=rnd.expovariate(1 / e["mtbf_saat"]))

    gun = baslangic.replace(hour=0, minute=0, second=0, microsecond=0)
    while gun < bitis:
        if gun.weekday() == 0:  # her pazartesi 06:00-08:00 planlı bakım
            s = gun.replace(hour=6)
            if baslangic <= s < bitis:
                olaylar.append(Olay(e["kod"], "Planlı Bakım", s, s + timedelta(hours=2), "Haftalık periyodik bakım"))
        gun += timedelta(days=1)

    olaylar.sort(key=lambda o: o.baslangic)
    return olaylar


def uret(baslangic: datetime | None = None, gun: int = 30, adim_dk: int = 5, tohum: int = 42) -> dict:
    """Ekipman listesi, sensör ölçümleri ve bakım kayıtları üretir."""
    rnd = random.Random(tohum)
    baslangic = baslangic or datetime(2026, 7, 1, tzinfo=timezone.utc)
    bitis = baslangic + timedelta(days=gun)
    adim = timedelta(minutes=adim_dk)

    olcumler: list[SensorOlcum] = []
    tum_olaylar: list[Olay] = []

    for e in EKIPMANLAR:
        olaylar = _olaylari_uret(e, baslangic, bitis, rnd)
        tum_olaylar.extend(olaylar)
        arizalar = [o for o in olaylar if o.tur == "Arıza"]
        sicaklik = 40.0
        t = baslangic
        while t < bitis:
            duruyor = any(o.baslangic <= t < o.bitis for o in olaylar)
            sonraki = next((a.baslangic for a in arizalar if a.baslangic > t), None)
            kalan_saat = (sonraki - t).total_seconds() / 3600 if sonraki else math.inf
            bozulma = max(0.0, 6 - kalan_saat) if kalan_saat < 6 else 0.0  # arızadan 6 saat önce belirti

            if duruyor:
                titresim = abs(rnd.gauss(0.2, 0.05))
                sicaklik += (30 - sicaklik) * 0.08
            else:
                titresim = max(0.5, rnd.gauss(2.6, 0.3) + bozulma * 0.9)
                hedef = 66 + bozulma * 3.5
                sicaklik += (hedef - sicaklik) * 0.25 + rnd.gauss(0, 0.6)

            olcumler.append(SensorOlcum(e["sensor"], e["kod"], t, "calisma", 0.0 if duruyor else 1.0))
            olcumler.append(SensorOlcum(e["sensor"], e["kod"], t, "titresim_mm_s", round(titresim, 2)))
            olcumler.append(SensorOlcum(e["sensor"], e["kod"], t, "motor_sicaklik_c", round(sicaklik, 1)))

            if e["kod"] == "FAN-01":  # fan çıkışındaki gaz sensörü
                ch4 = max(0.0, rnd.gauss(0.25, 0.06))
                if rnd.random() < 0.0008:
                    ch4 = rnd.uniform(1.0, 1.4)
                olcumler.append(SensorOlcum("MG-IOT-3002", e["kod"], t, "ch4_yuzde", round(ch4, 2)))
                olcumler.append(SensorOlcum("MG-IOT-3003", e["kod"], t, "co_ppm", round(max(0.0, rnd.gauss(9, 2)), 1)))
            t += adim

    tum_olaylar.sort(key=lambda o: (o.baslangic, o.ekipman_kodu))
    kayitlar = []
    for i, o in enumerate(tum_olaylar, start=1):
        kayitlar.append({
            "kayit_no": f"BK-{o.baslangic:%y%m}-{i:05d}",
            "ekipman_kodu": o.ekipman_kodu,
            "tur": o.tur,
            "baslangic": o.baslangic.isoformat(),
            "bitis": o.bitis.isoformat(),
            "aciklama": o.aciklama,
            "kaynak": "Power App",
        })

    return {"ekipmanlar": EKIPMANLAR, "olcumler": olcumler, "bakim_kayitlari": kayitlar}


def dosyalara_yaz(veri: dict, klasor: str | Path) -> dict[str, Path]:
    klasor = Path(klasor)
    klasor.mkdir(parents=True, exist_ok=True)
    yollar = {
        "ekipman": klasor / "ekipman.csv",
        "olcumler": klasor / "ot_olcumler.csv",
        "bakim": klasor / "bakim_kayitlari.csv",
    }
    with yollar["ekipman"].open("w", newline="", encoding="utf-8") as f:
        alanlar = ["kod", "ad", "lokasyon", "tip", "kritiklik", "sensor", "planli_gunluk_saat"]
        w = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
        w.writeheader()
        w.writerows(veri["ekipmanlar"])
    csv_yaz(veri["olcumler"], yollar["olcumler"])
    with yollar["bakim"].open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(veri["bakim_kayitlari"][0].keys()))
        w.writeheader()
        w.writerows(veri["bakim_kayitlari"])
    return yollar


def add_cli(alt) -> None:
    p = alt.add_parser("sentetik", help="Demo için sentetik ekipman, OT ölçümü ve bakım kaydı üretir")
    p.add_argument("--gun", type=int, default=30)
    p.add_argument("--baslangic", default="2026-07-01", help="YYYY-AA-GG (UTC)")
    p.add_argument("--tohum", type=int, default=42)
    p.add_argument("--cikti", default="output/sentetik")

    def calistir(a) -> int:
        bas = datetime.fromisoformat(a.baslangic).replace(tzinfo=timezone.utc)
        veri = uret(bas, a.gun, tohum=a.tohum)
        yollar = dosyalara_yaz(veri, a.cikti)
        print(f"{len(veri['olcumler'])} ölçüm, {len(veri['bakim_kayitlari'])} bakım kaydı üretildi (SENTETİK)")
        for ad, yol in yollar.items():
            print(f"  {ad}: {yol}")
        return 0

    p.set_defaults(func=calistir)
