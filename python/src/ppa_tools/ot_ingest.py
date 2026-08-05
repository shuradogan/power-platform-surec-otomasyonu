"""Maden Güvenlik IoT sensör verisini OT kaynağı olarak içeri alır.

Akış:
    OT ağ geçidi (salt okunur) ──► normalize ──► eşik/alarm ──► duruş tespiti
                                                   │                 │
                                                   ▼                 ▼
                                    Dataverse ppa_sensorolcum   Power BI (duruş, MTBF)

OT ağına hiçbir şey yazılmaz; yalnızca okunur.
"""

from __future__ import annotations

import csv
import json
import logging
import math
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

log = logging.getLogger(__name__)

CSV_ALANLARI = ["sensor_id", "ekipman_kodu", "zaman", "metrik", "deger", "alarm"]


@dataclass(frozen=True)
class SensorOlcum:
    sensor_id: str
    ekipman_kodu: str
    zaman: datetime  # UTC, timezone-aware
    metrik: str
    deger: float
    alarm: bool = False

    @property
    def anahtar(self) -> str:
        return f"{self.sensor_id}|{self.metrik}|{self.zaman.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"


@dataclass(frozen=True)
class DurusOlayi:
    ekipman_kodu: str
    baslangic: datetime
    bitis: datetime | None  # None: pencere sonunda hâlâ duruyor

    @property
    def sure_dk(self) -> float | None:
        if self.bitis is None:
            return None
        return (self.bitis - self.baslangic).total_seconds() / 60


# --- okuma ----------------------------------------------------------------

def _zaman(deger: str) -> datetime:
    z = datetime.fromisoformat(deger.strip().replace("Z", "+00:00"))
    if z.tzinfo is None:  # ağ geçidi bazı cihazlarda yerel saat gönderiyor (UTC+3)
        z = z.replace(tzinfo=timezone(timedelta(hours=3)))
    return z.astimezone(timezone.utc)


def _olcum(sensor_id: str, ekipman: str, zaman: str, metrik: str, deger) -> SensorOlcum | None:
    try:
        d = float(deger)
        if math.isnan(d) or math.isinf(d):
            return None
        return SensorOlcum(sensor_id.strip(), ekipman.strip(), _zaman(zaman), metrik.strip(), d)
    except (TypeError, ValueError):
        return None


def tekillestir(olcumler: Iterable[SensorOlcum]) -> list[SensorOlcum]:
    """Aynı sensör/metrik/zaman için son geleni tutar, zamana göre sıralar."""
    tekil: dict[str, SensorOlcum] = {}
    for o in olcumler:
        tekil[o.anahtar] = o
    return sorted(tekil.values(), key=lambda o: (o.ekipman_kodu, o.metrik, o.zaman))


def csv_oku(yol: str | Path) -> list[SensorOlcum]:
    sonuc, hatali = [], 0
    with Path(yol).open(encoding="utf-8") as f:
        for satir in csv.DictReader(f):
            o = _olcum(satir.get("sensor_id", ""), satir.get("ekipman_kodu", ""),
                       satir.get("zaman", ""), satir.get("metrik", ""), satir.get("deger"))
            if o is None:
                hatali += 1
                continue
            sonuc.append(o)
    if hatali:
        log.warning("%s: %d hatalı satır atlandı", yol, hatali)
    return tekillestir(sonuc)


def csv_yaz(olcumler: Iterable[SensorOlcum], yol: str | Path) -> None:
    with Path(yol).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_ALANLARI)
        for o in olcumler:
            w.writerow([o.sensor_id, o.ekipman_kodu, o.zaman.isoformat(), o.metrik, o.deger, int(o.alarm)])


def api_oku(temel_url: str, token: str, baslangic: datetime, bitis: datetime, session=None) -> list[SensorOlcum]:
    """OT ağ geçidinin REST uç noktasından sayfalı okuma.

    Beklenen yanıt: {"items": [{"deviceId","assetCode","ts","metric","value"}], "next": "<url>|null"}
    """
    import requests

    s = session or requests.Session()
    url = f"{temel_url}/readings"
    params = {"from": baslangic.isoformat(), "to": bitis.isoformat(), "pageSize": 5000}
    sonuc: list[SensorOlcum] = []
    while url:
        r = s.get(url, params=params, headers={"Authorization": f"Bearer {token}"}, timeout=60)
        r.raise_for_status()
        veri = r.json()
        for it in veri.get("items", []):
            o = _olcum(it.get("deviceId", ""), it.get("assetCode", ""), it.get("ts", ""),
                       it.get("metric", ""), it.get("value"))
            if o:
                sonuc.append(o)
        url, params = veri.get("next"), None
    return tekillestir(sonuc)


# --- eşikler ve alarm -----------------------------------------------------

def esikleri_yukle(yol: str | Path) -> dict[str, dict]:
    with Path(yol).open(encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


def alarm_mi(o: SensorOlcum, esikler: dict[str, dict]) -> bool:
    e = esikler.get(o.metrik)
    if not e:
        return False
    if "max" in e and o.deger >= e["max"]:
        return True
    if "min" in e and o.deger <= e["min"]:
        return True
    return False


def alarm_isaretle(olcumler: Iterable[SensorOlcum], esikler: dict[str, dict]) -> list[SensorOlcum]:
    return [replace(o, alarm=alarm_mi(o, esikler)) for o in olcumler]


# --- duruş tespiti --------------------------------------------------------

def durus_tespit(olcumler: Iterable[SensorOlcum], min_dk: float = 5, metrik: str = "calisma",
                 azami_bosluk_dk: float = 30) -> list[DurusOlayi]:
    """`calisma` sinyalinin 1→0→1 geçişlerinden duruş olaylarını çıkarır.

    - Duruş başlangıcı: ilk 0 okunan zaman; bitişi: ilk tekrar 1 okunan zaman.
    - `azami_bosluk_dk` üzerindeki veri boşlukları duruş sayılmaz (iletişim kopukluğu olabilir);
      boşluk sırasında açık olay varsa boşluğun başında kapatılır.
    """
    ekipmana_gore: dict[str, list[SensorOlcum]] = defaultdict(list)
    for o in olcumler:
        if o.metrik == metrik:
            ekipmana_gore[o.ekipman_kodu].append(o)

    olaylar: list[DurusOlayi] = []
    for ekipman, seri in ekipmana_gore.items():
        seri.sort(key=lambda o: o.zaman)
        acik: datetime | None = None
        onceki: SensorOlcum | None = None
        for o in seri:
            if onceki and (o.zaman - onceki.zaman) > timedelta(minutes=azami_bosluk_dk):
                if acik is not None:
                    olaylar.append(DurusOlayi(ekipman, acik, onceki.zaman))
                    acik = None
                log.info("%s: %s sonrası veri boşluğu", ekipman, onceki.zaman)
            calisiyor = o.deger >= 0.5
            if not calisiyor and acik is None:
                acik = o.zaman
            elif calisiyor and acik is not None:
                olaylar.append(DurusOlayi(ekipman, acik, o.zaman))
                acik = None
            onceki = o
        if acik is not None:
            olaylar.append(DurusOlayi(ekipman, acik, None))

    return sorted(
        (d for d in olaylar if d.sure_dk is None or d.sure_dk >= min_dk),
        key=lambda d: (d.ekipman_kodu, d.baslangic),
    )


# --- özet ve Dataverse ----------------------------------------------------

def saatlik_ozet(olcumler: Iterable[SensorOlcum]) -> list[dict]:
    gruplar: dict[tuple, list[SensorOlcum]] = defaultdict(list)
    for o in olcumler:
        saat = o.zaman.replace(minute=0, second=0, microsecond=0)
        gruplar[(o.ekipman_kodu, o.metrik, saat)].append(o)
    satirlar = []
    for (ekipman, metrik, saat), g in sorted(gruplar.items()):
        degerler = [o.deger for o in g]
        satirlar.append({
            "ekipman_kodu": ekipman,
            "metrik": metrik,
            "saat": saat.isoformat(),
            "adet": len(g),
            "ort": round(sum(degerler) / len(g), 3),
            "min": min(degerler),
            "max": max(degerler),
            "alarm_adet": sum(o.alarm for o in g),
        })
    return satirlar


def dataverse_satiri(o: SensorOlcum) -> dict:
    return {
        "ppa_anahtar": o.anahtar,
        "ppa_sensorid": o.sensor_id,
        "ppa_zaman": o.zaman.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ppa_metrik": o.metrik,
        "ppa_deger": o.deger,
        "ppa_alarm": o.alarm,
        "ppa_Ekipman@odata.bind": f"/ppa_ekipmans(ppa_ekipmankodu='{o.ekipman_kodu}')",
    }


def _dict_csv(satirlar: list[dict], yol: Path, alanlar: list[str] | None = None) -> None:
    with yol.open("w", newline="", encoding="utf-8") as f:
        alanlar = alanlar or (list(satirlar[0].keys()) if satirlar else ["bos"])
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(satirlar)


def add_cli(alt) -> None:
    p = alt.add_parser("ot-aktar", help="IoT/OT sensör verisini işler: alarm, duruş, saatlik özet, Dataverse")
    kaynak = p.add_mutually_exclusive_group(required=True)
    kaynak.add_argument("--csv", help="Ağ geçidi CSV dışa aktarımı")
    kaynak.add_argument("--api-saat", type=int, help="Son N saati OT ağ geçidi API'sinden çek")
    p.add_argument("--esikler", default="config/ot_esikler.json")
    p.add_argument("--cikti", default="output/ot")
    p.add_argument("--min-durus-dk", type=float, default=5)
    p.add_argument("--dataverse", action="store_true", help="Yalnız alarmlı ölçümleri Dataverse'e yaz")

    def calistir(a) -> int:
        from ppa_tools.config import Ayarlar

        ayarlar = Ayarlar()
        if a.csv:
            olcumler = csv_oku(a.csv)
        else:
            bitis = datetime.now(timezone.utc)
            olcumler = api_oku(ayarlar.iot_api_base, ayarlar.iot_api_token, bitis - timedelta(hours=a.api_saat), bitis)

        olcumler = alarm_isaretle(olcumler, esikleri_yukle(a.esikler))
        duruslar = durus_tespit(olcumler, min_dk=a.min_durus_dk)
        ozet = saatlik_ozet(olcumler)
        alarmlar = [o for o in olcumler if o.alarm]

        cikti = Path(a.cikti)
        cikti.mkdir(parents=True, exist_ok=True)
        csv_yaz(alarmlar, cikti / "ot_alarmlar.csv")
        _dict_csv(ozet, cikti / "ot_saatlik.csv")
        _dict_csv(
            [{"ekipman_kodu": d.ekipman_kodu, "baslangic": d.baslangic.isoformat(),
              "bitis": d.bitis.isoformat() if d.bitis else "", "sure_dk": round(d.sure_dk or 0, 1)}
             for d in duruslar],
            cikti / "ot_duruslar.csv",
            ["ekipman_kodu", "baslangic", "bitis", "sure_dk"],
        )
        print(f"{len(olcumler)} ölçüm · {len(alarmlar)} alarm · {len(duruslar)} duruş · {len(ozet)} saatlik özet → {cikti}")

        if a.dataverse:
            from ppa_tools.dataverse import DataverseClient

            adet = DataverseClient(ayarlar).toplu_upsert(
                "ppa_sensorolcums", "ppa_anahtar", (dataverse_satiri(o) for o in alarmlar))
            print(f"Dataverse: {adet} alarmlı ölçüm yazıldı")
        return 0

    p.set_defaults(func=calistir)
