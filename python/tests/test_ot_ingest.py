from datetime import datetime, timedelta, timezone

import pytest

from ppa_tools import ot_ingest as ot
from ppa_tools.synthetic import uret

T0 = datetime(2026, 9, 1, 8, 0, tzinfo=timezone.utc)


def seri(degerler, ekipman="KNV-01", adim_dk=5, baslangic=T0):
    return [
        ot.SensorOlcum("S1", ekipman, baslangic + timedelta(minutes=i * adim_dk), "calisma", float(d))
        for i, d in enumerate(degerler)
    ]


def test_esik_ustu_alarm_isaretlenir():
    esikler = {"titresim_mm_s": {"max": 7.1}, "motor_sicaklik_c": {"max": 90}}
    olcumler = [
        ot.SensorOlcum("S1", "KNV-01", T0, "titresim_mm_s", 7.5),
        ot.SensorOlcum("S1", "KNV-01", T0, "titresim_mm_s", 3.0),
        ot.SensorOlcum("S1", "KNV-01", T0, "motor_sicaklik_c", 95),
        ot.SensorOlcum("S1", "KNV-01", T0, "bilinmeyen", 1e9),
    ]
    assert [o.alarm for o in ot.alarm_isaretle(olcumler, esikler)] == [True, False, True, False]


def test_durus_baslangic_ve_bitis():
    olaylar = ot.durus_tespit(seri([1, 1, 0, 0, 0, 1, 1]))
    assert len(olaylar) == 1
    assert olaylar[0].baslangic == T0 + timedelta(minutes=10)
    assert olaylar[0].sure_dk == 15


def test_kisa_durus_filtrelenir():
    assert ot.durus_tespit(seri([1, 0, 1]), min_dk=10) == []


def test_pencere_sonunda_acik_durus():
    olaylar = ot.durus_tespit(seri([1, 1, 0, 0]))
    assert olaylar[0].bitis is None and olaylar[0].sure_dk is None


def test_veri_boslugu_durus_sayilmaz():
    once = seri([1, 0, 0])
    sonra = seri([0, 1], baslangic=T0 + timedelta(hours=3))
    olaylar = ot.durus_tespit(once + sonra)
    # boşluktan önceki duruş boşluk başında kapanır, sonraki ayrı olay olur
    assert len(olaylar) == 2
    assert olaylar[0].bitis == T0 + timedelta(minutes=10)


def test_csv_tekillestirir_ve_hatali_satiri_atlar(tmp_path):
    yol = tmp_path / "olcum.csv"
    yol.write_text(
        "sensor_id,ekipman_kodu,zaman,metrik,deger\n"
        "S1,KNV-01,2026-09-01T08:00:00Z,titresim_mm_s,2.5\n"
        "S1,KNV-01,2026-09-01T08:00:00Z,titresim_mm_s,2.7\n"  # tekrar: son gelen kalır
        "S1,KNV-01,2026-09-01T11:05:00,titresim_mm_s,2.9\n"   # tz yok: UTC+3 kabul edilir
        "S1,KNV-01,bozuk,titresim_mm_s,2.5\n"
        "S1,KNV-01,2026-09-01T08:10:00Z,titresim_mm_s,nan\n",
        encoding="utf-8",
    )
    olcumler = ot.csv_oku(yol)
    assert len(olcumler) == 2
    assert olcumler[0].deger == 2.7
    assert olcumler[1].zaman == datetime(2026, 9, 1, 8, 5, tzinfo=timezone.utc)


def test_dataverse_satiri_alternatif_anahtar_ile_baglar():
    s = ot.dataverse_satiri(ot.SensorOlcum("S1", "KNV-01", T0, "co_ppm", 12.0, True))
    assert s["ppa_anahtar"] == "S1|co_ppm|20260901T080000Z"
    assert s["ppa_Ekipman@odata.bind"] == "/ppa_ekipmans(ppa_ekipmankodu='KNV-01')"
    assert s["ppa_alarm"] is True


def test_saatlik_ozet():
    olcumler = [
        ot.SensorOlcum("S1", "KNV-01", T0 + timedelta(minutes=m), "titresim_mm_s", v, v > 7)
        for m, v in [(0, 2.0), (20, 4.0), (50, 9.0), (65, 1.0)]
    ]
    ozet = ot.saatlik_ozet(olcumler)
    assert len(ozet) == 2
    assert ozet[0]["adet"] == 3 and ozet[0]["ort"] == 5.0 and ozet[0]["alarm_adet"] == 1


def test_sentetik_veride_arizalar_durus_olarak_bulunur():
    veri = uret(T0, gun=14)
    duruslar = ot.durus_tespit(veri["olcumler"])
    kayitlar = veri["bakim_kayitlari"]
    assert duruslar and kayitlar
    # her duruş bir bakım kaydı ile örtüşmeli
    for d in duruslar:
        assert any(
            k["ekipman_kodu"] == d.ekipman_kodu
            and datetime.fromisoformat(k["baslangic"]) <= d.baslangic < datetime.fromisoformat(k["bitis"])
            + timedelta(minutes=5)
            for k in kayitlar
        ), d


@pytest.mark.parametrize("deger,beklenen", [(0.0, True), (1.0, False)])
def test_calisma_esigi(deger, beklenen):
    olaylar = ot.durus_tespit(seri([deger, deger]), min_dk=0)
    assert bool(olaylar) is beklenen
