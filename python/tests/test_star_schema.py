from ppa_tools import star_schema as ss

EKIPMAN = [
    {"kod": "KNV-01", "ad": "Ana Konveyör", "lokasyon": "Galeri-1", "tip": "Konveyör",
     "kritiklik": "Kritik", "planli_gunluk_saat": "24"},
    {"kod": "PMP-01", "ad": "Drenaj Pompası", "lokasyon": "Kuyu Dibi", "tip": "Pompa",
     "kritiklik": "Kritik", "planli_gunluk_saat": "24"},
]

# 2 günlük pencere, KNV-01: 2 arıza (60 + 120 dk) + 1 planlı bakım (120 dk)
BAKIM = [
    {"kayit_no": "BK-1", "ekipman_kodu": "KNV-01", "tur": "Arıza",
     "baslangic": "2026-09-01T05:00:00+00:00", "bitis": "2026-09-01T06:00:00+00:00"},
    {"kayit_no": "BK-2", "ekipman_kodu": "KNV-01", "tur": "Planlı Bakım",
     "baslangic": "2026-09-01T10:00:00+00:00", "bitis": "2026-09-01T12:00:00+00:00"},
    {"kayit_no": "BK-3", "ekipman_kodu": "KNV-01", "tur": "Arıza",
     "baslangic": "2026-09-02T20:00:00+00:00", "bitis": "2026-09-02T22:00:00+00:00"},
    {"kayit_no": "BK-4", "ekipman_kodu": "PMP-01", "tur": "Arıza",
     "baslangic": "2026-09-02T07:00:00+00:00", "bitis": ""},
]


def test_boyutlar_ve_anahtarlar():
    s = ss.olustur(EKIPMAN, BAKIM)
    t = s.tablolar
    assert [e["EkipmanKodu"] for e in t["DimEkipman"]] == ["KNV-01", "PMP-01"]
    # 2026-09-02T22:00Z = 03 Eylül 01:00 İstanbul -> tarih aralığı 3 gün
    assert [d["TarihKey"] for d in t["DimTarih"]] == [20260901, 20260902, 20260903]
    assert t["DimTarih"][0]["Ay"] == "Eylül"
    assert len(t["FactPlanliCalisma"]) == 2 * 3


def test_yerel_saat_ve_vardiya():
    f = ss.olustur(EKIPMAN, BAKIM).tablolar["FactBakimOlayi"]
    assert f[0]["Baslangic"] == "2026-09-01 08:00" and f[0]["VardiyaKey"] == 1
    assert f[2]["TarihKey"] == 20260902 and f[2]["VardiyaKey"] == 2  # 23:00 yerel
    assert f[3]["Acik"] == 1 and f[3]["DurusDk"] == ""


def test_mtbf_mttr_hesabi():
    m = ss.guvenilirlik_metrikleri(ss.olustur(EKIPMAN, BAKIM))["KNV-01"]
    # planlı 72 sa, toplam duruş 5 sa, 2 arıza, arızi duruş 3 sa
    assert m["ariza"] == 2
    assert m["mtbf_saat"] == round((72 - 5) / 2, 1)
    assert m["mttr_saat"] == 1.5
    assert m["kullanilabilirlik"] == round(67 / 72, 4)


def test_acik_ariza_mtbfye_girmez():
    m = ss.guvenilirlik_metrikleri(ss.olustur(EKIPMAN, BAKIM))["PMP-01"]
    assert m["ariza"] == 0 and m["mtbf_saat"] is None


def test_csv_yazar(tmp_path):
    yollar = ss.olustur(EKIPMAN, BAKIM).yaz(tmp_path)
    assert {p.stem for p in yollar} >= {"DimTarih", "FactBakimOlayi", "FactPlanliCalisma"}
    assert (tmp_path / "FactBakimOlayi.csv").read_text(encoding="utf-8").startswith("KayitNo,")
