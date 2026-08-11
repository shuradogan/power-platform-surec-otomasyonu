"""Bakım kayıtları + OT verisinden Power BI için star schema üretir.

Boyutlar : DimTarih, DimEkipman, DimOlayTuru, DimVardiya
Olgular  : FactBakimOlayi   (Power App kayıtları – arıza / planlı bakım)
           FactIoTDurus     (OT sinyalinden tespit edilen duruşlar)
           FactPlanliCalisma(ekipman × gün planlı çalışma saati)
           FactSensorSaatlik(saatlik sensör özeti)

Saatler İstanbul yerel saatine (UTC+3, yaz saati uygulaması yok) çevrilir.
Duruş süresi olayın başladığı güne yazılır (gün sınırını aşan olaylar bölünmez).
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ISTANBUL = timezone(timedelta(hours=3))

OLAY_TURLERI = ["Arıza", "Planlı Bakım", "Kestirimci Bakım", "Kontrol"]
VARDIYALAR = [  # (anahtar, ad, başlangıç saati, bitiş saati)
    (1, "08-16", 8, 16),
    (2, "16-24", 16, 24),
    (3, "00-08", 0, 8),
]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def _yerel(deger: str) -> datetime:
    z = datetime.fromisoformat(deger.replace("Z", "+00:00"))
    if z.tzinfo is None:
        z = z.replace(tzinfo=ISTANBUL)
    return z.astimezone(ISTANBUL)


def tarih_anahtari(d: date | datetime) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def vardiya_anahtari(z: datetime) -> int:
    for anahtar, _, bas, bit in VARDIYALAR:
        if bas <= z.hour < bit:
            return anahtar
    return 3


def _oku(yol: Path) -> list[dict]:
    if not yol.exists():
        return []
    with yol.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _yaz(satirlar: list[dict], yol: Path) -> None:
    with yol.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()) if satirlar else ["bos"])
        w.writeheader()
        w.writerows(satirlar)


@dataclass
class StarSchema:
    tablolar: dict[str, list[dict]]

    def yaz(self, klasor: str | Path) -> list[Path]:
        klasor = Path(klasor)
        klasor.mkdir(parents=True, exist_ok=True)
        yollar = []
        for ad, satirlar in self.tablolar.items():
            yol = klasor / f"{ad}.csv"
            _yaz(satirlar, yol)
            yollar.append(yol)
        return yollar


def dim_tarih(bas: date, bit: date) -> list[dict]:
    satirlar = []
    d = bas
    while d <= bit:
        satirlar.append({
            "TarihKey": tarih_anahtari(d),
            "Tarih": d.isoformat(),
            "Yil": d.year,
            "Ceyrek": f"Ç{(d.month - 1) // 3 + 1}",
            "AyNo": d.month,
            "Ay": AYLAR[d.month - 1],
            "YilAy": f"{d.year}-{d.month:02d}",
            "Hafta": d.isocalendar()[1],
            "GunAdi": GUNLER[d.weekday()],
            "HaftaSonu": int(d.weekday() >= 5),
        })
        d += timedelta(days=1)
    return satirlar


def olustur(ekipman: list[dict], bakim: list[dict], iot_durus: list[dict] | None = None,
            sensor_saatlik: list[dict] | None = None) -> StarSchema:
    iot_durus = iot_durus or []
    sensor_saatlik = sensor_saatlik or []

    ekipman_key = {e["kod"]: i for i, e in enumerate(sorted(ekipman, key=lambda e: e["kod"]), start=1)}
    dim_ekipman = [{
        "EkipmanKey": ekipman_key[e["kod"]],
        "EkipmanKodu": e["kod"],
        "EkipmanAd": e["ad"],
        "Lokasyon": e["lokasyon"],
        "Tip": e["tip"],
        "Kritiklik": e["kritiklik"],
    } for e in sorted(ekipman, key=lambda e: e["kod"])]

    tur_key = {t: i for i, t in enumerate(OLAY_TURLERI, start=1)}
    dim_tur = [{"OlayTuruKey": k, "OlayTuru": t, "PlanDisi": int(t == "Arıza")} for t, k in tur_key.items()]
    dim_vardiya = [{"VardiyaKey": k, "Vardiya": ad} for k, ad, _, _ in VARDIYALAR]

    fact_bakim, tarihler = [], []
    for k in bakim:
        bas = _yerel(k["baslangic"])
        bit = _yerel(k["bitis"]) if k.get("bitis") else None
        tarihler.append(bas.date())
        if bit:
            tarihler.append(bit.date())
        fact_bakim.append({
            "KayitNo": k["kayit_no"],
            "EkipmanKey": ekipman_key[k["ekipman_kodu"]],
            "OlayTuruKey": tur_key.get(k["tur"], tur_key["Kontrol"]),
            "TarihKey": tarih_anahtari(bas),
            "VardiyaKey": vardiya_anahtari(bas),
            "Baslangic": bas.strftime("%Y-%m-%d %H:%M"),
            "Bitis": bit.strftime("%Y-%m-%d %H:%M") if bit else "",
            "DurusDk": round((bit - bas).total_seconds() / 60, 1) if bit else "",
            "Acik": int(bit is None),
            "Kaynak": k.get("kaynak", ""),
        })

    fact_iot = []
    for d in iot_durus:
        bas = _yerel(d["baslangic"])
        tarihler.append(bas.date())
        fact_iot.append({
            "EkipmanKey": ekipman_key[d["ekipman_kodu"]],
            "TarihKey": tarih_anahtari(bas),
            "VardiyaKey": vardiya_anahtari(bas),
            "Baslangic": bas.strftime("%Y-%m-%d %H:%M"),
            "SureDk": d.get("sure_dk") or "",
        })

    fact_sensor = []
    for s in sensor_saatlik:
        saat = _yerel(s["saat"])
        fact_sensor.append({
            "EkipmanKey": ekipman_key[s["ekipman_kodu"]],
            "TarihKey": tarih_anahtari(saat),
            "Saat": saat.hour,
            "Metrik": s["metrik"],
            "Ortalama": s["ort"],
            "Maksimum": s["max"],
            "AlarmAdet": s["alarm_adet"],
        })

    if not tarihler:
        raise ValueError("Bakım kaydı veya duruş verisi yok; tarih aralığı belirlenemedi")
    bas_tarih, bit_tarih = min(tarihler), max(tarihler)

    fact_plan = []
    for e in ekipman:
        saat = float(e.get("planli_gunluk_saat") or 24)
        d = bas_tarih
        while d <= bit_tarih:
            fact_plan.append({"EkipmanKey": ekipman_key[e["kod"]], "TarihKey": tarih_anahtari(d), "PlanliSaat": saat})
            d += timedelta(days=1)

    return StarSchema({
        "DimTarih": dim_tarih(bas_tarih, bit_tarih),
        "DimEkipman": dim_ekipman,
        "DimOlayTuru": dim_tur,
        "DimVardiya": dim_vardiya,
        "FactBakimOlayi": fact_bakim,
        "FactIoTDurus": fact_iot,
        "FactPlanliCalisma": fact_plan,
        "FactSensorSaatlik": fact_sensor,
    })


def guvenilirlik_metrikleri(schema: StarSchema) -> dict[str, dict]:
    """DAX ölçülerinin Python karşılığı; rapor değerlerini çapraz kontrol için.

    MTBF = (planlı süre - toplam duruş) / arıza sayısı
    MTTR = arızi duruş / arıza sayısı
    """
    t = schema.tablolar
    ariza_key = next(r["OlayTuruKey"] for r in t["DimOlayTuru"] if r["OlayTuru"] == "Arıza")
    planli = defaultdict(float)
    for r in t["FactPlanliCalisma"]:
        planli[r["EkipmanKey"]] += float(r["PlanliSaat"])
    durus, ariza_durus, ariza_adet = defaultdict(float), defaultdict(float), defaultdict(int)
    for r in t["FactBakimOlayi"]:
        if r["DurusDk"] == "":
            continue
        dk = float(r["DurusDk"])
        durus[r["EkipmanKey"]] += dk / 60
        if r["OlayTuruKey"] == ariza_key:
            ariza_durus[r["EkipmanKey"]] += dk / 60
            ariza_adet[r["EkipmanKey"]] += 1

    sonuc = {}
    for e in t["DimEkipman"]:
        k = e["EkipmanKey"]
        fiili = planli[k] - durus[k]
        n = ariza_adet[k]
        sonuc[e["EkipmanKodu"]] = {
            "ariza": n,
            "planli_saat": round(planli[k], 1),
            "durus_saat": round(durus[k], 2),
            "mtbf_saat": round(fiili / n, 1) if n else None,
            "mttr_saat": round(ariza_durus[k] / n, 2) if n else None,
            "kullanilabilirlik": round(fiili / planli[k], 4) if planli[k] else None,
        }
    return sonuc


def add_cli(alt) -> None:
    p = alt.add_parser("star-schema", help="Power BI için boyut/olgu CSV'leri üretir")
    p.add_argument("--veri", default="output/sentetik", help="ekipman.csv ve bakim_kayitlari.csv klasörü")
    p.add_argument("--ot", default="output/ot", help="ot_duruslar.csv ve ot_saatlik.csv klasörü (opsiyonel)")
    p.add_argument("--cikti", default="output/powerbi")

    def calistir(a) -> int:
        veri, ot = Path(a.veri), Path(a.ot)
        schema = olustur(
            _oku(veri / "ekipman.csv"),
            _oku(veri / "bakim_kayitlari.csv"),
            _oku(ot / "ot_duruslar.csv"),
            _oku(ot / "ot_saatlik.csv"),
        )
        for yol in schema.yaz(a.cikti):
            print(f"  {yol}")
        print("\nEkipman   Arıza  MTBF(sa)  MTTR(sa)  Kullanılabilirlik")
        for kod, m in guvenilirlik_metrikleri(schema).items():
            print(f"{kod:<9} {m['ariza']:>5}  {m['mtbf_saat'] or '-':>8}  {m['mttr_saat'] or '-':>8}  "
                  f"{(m['kullanilabilirlik'] or 0):>16.1%}")
        return 0

    p.set_defaults(func=calistir)
