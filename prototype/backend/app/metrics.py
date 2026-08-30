"""MTBF / MTTR – Power BI ölçüleriyle aynı tanım.

MTBF = (planlı çalışma − toplam duruş) / kapanmış arıza sayısı
MTTR = arızi duruş / kapanmış arıza sayısı
Pencere dışına taşan kayıtlar pencereye kırpılır.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models import BakimKaydi, Durum, Ekipman, EkipmanMetrik, Tur


def _utc(z: datetime) -> datetime:
    return z.replace(tzinfo=timezone.utc) if z.tzinfo is None else z


def _kirp(bas: datetime, bit: datetime, p_bas: datetime, p_bit: datetime) -> float:
    bas, bit = _utc(bas), _utc(bit)
    s = max(bas, p_bas)
    e = min(bit, p_bit)
    return max((e - s).total_seconds() / 3600, 0.0)


def hesapla(ekipmanlar: list[Ekipman], kayitlar: list[BakimKaydi], bitis: datetime, gun: int) -> list[EkipmanMetrik]:
    bitis = _utc(bitis)
    baslangic = bitis - timedelta(days=gun)
    sonuc = []
    for e in ekipmanlar:
        ilgili = [k for k in kayitlar if k.ekipman_id == e.id and k.bitis and k.durum == Durum.KAPANDI]
        planli = e.planli_gunluk_saat * gun
        durus = sum(_kirp(k.baslangic, k.bitis, baslangic, bitis) for k in ilgili)
        arizalar = [k for k in ilgili if k.tur == Tur.ARIZA and baslangic <= _utc(k.baslangic) < bitis]
        ariza_durus = sum(_kirp(k.baslangic, k.bitis, baslangic, bitis) for k in arizalar)
        n = len(arizalar)
        fiili = max(planli - durus, 0.0)
        sonuc.append(EkipmanMetrik(
            ekipman_kodu=e.kod,
            ekipman_ad=e.ad,
            ariza=n,
            planli_saat=round(planli, 1),
            durus_saat=round(durus, 2),
            mtbf_saat=round(fiili / n, 1) if n else None,
            mttr_saat=round(ariza_durus / n, 2) if n else None,
            kullanilabilirlik=round(fiili / planli, 4) if planli else None,
        ))
    return sonuc
