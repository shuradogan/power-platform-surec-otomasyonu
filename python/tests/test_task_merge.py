from datetime import date
from pathlib import Path

import pytest

from ppa_tools import task_merge as tm
from ppa_tools.rehber import Rehber, normalize

KOK = Path(__file__).resolve().parents[1]
REHBER = Rehber.csvden(KOK / "config" / "kisiler.csv")


def kaynaklar():
    o = KOK / "ornekler" / "gorevler"
    return (
        tm.robotaksi_sheets(tm._csv(o / "robotaksi_sheets.csv"))
        + tm.phy_planner(tm._csv(o / "phy_planner.csv"))
        + tm.tubitak_excel(tm._csv(o / "tubitak_is_paketleri.csv"))
    )


@pytest.mark.parametrize("girdi,beklenen", [
    ("2026-09-12", date(2026, 9, 12)),
    ("05.09.2026", date(2026, 9, 5)),
    ("05/09/2026", date(2026, 9, 5)),
    ("", None),
    ("gelecek hafta", None),
])
def test_tarih_coz(girdi, beklenen):
    assert tm.tarih_coz(girdi) == beklenen


@pytest.mark.parametrize("girdi,beklenen", [
    ("Devam", "Devam Ediyor"), ("Completed", "Tamamlandı"), ("Not started", "Yapılacak"),
    ("Bloke", "Engellendi"), ("60", "Devam Ediyor"), ("100", "Tamamlandı"), ("0", "Yapılacak"),
    ("", "Yapılacak"),
])
def test_durum_coz(girdi, beklenen):
    assert tm.durum_coz(girdi) == beklenen


def test_rehber_cozumleme():
    assert normalize("Şerit İŞLEM Öğesi") == "serit islem ogesi"
    assert REHBER.bul("Ayşe").eposta == "ayse.yilmaz@contoso.com"
    assert REHBER.bul("M. Kaya").eposta == "mehmet.kaya@contoso.com"
    assert REHBER.bul("zey").eposta == "zeynep.demir@contoso.com"
    assert REHBER.bul("Mehmet") is None  # iki Mehmet var: belirsiz


def test_kaynaklar_okunur():
    g = kaynaklar()
    assert len(g) == 12
    assert {x.ekip for x in g} == {"Robotaksi", "PHY", "TÜBİTAK"}
    planner = next(x for x in g if x.kaynak_id == "planner:p-102")
    assert planner.sorumlu == "Deniz Arslan"  # çoklu atamada ilk kişi
    tubitak = next(x for x in g if x.kaynak_id == "xlsx:İP-2.2")
    assert tubitak.baslik.startswith("İP-2.2 ") and tubitak.durum == "Devam Ediyor"


def test_ekipler_arasi_tekrar_ortak_gorev_olur():
    gorevler, birlesen = tm.tekillestir(tm.sorumlulari_coz(kaynaklar(), REHBER))
    assert len(gorevler) == 11 and len(birlesen) == 1
    saha = next(g for g in gorevler if g.baslik == "Test sahası rezervasyonu")
    assert saha.ekip == "Ortak"
    assert saha.durum == "Tamamlandı"          # en ileri durum
    assert saha.son_tarih == date(2026, 9, 5)  # en erken tarih


def test_sorumlusu_belirsiz_gorev_isaretlenir():
    gorevler = tm.sorumlulari_coz(kaynaklar(), REHBER)
    kamera = next(g for g in gorevler if g.baslik.startswith("Araç içi kamera"))
    assert kamera.sorumlu == "Mehmet" and kamera.sorumlu_eposta == ""


def test_dataverse_satiri():
    g = tm.Gorev("Lidar raporu", "Robotaksi", "Google Sheets", "gs:2", "Ayşe", "ayse.yilmaz@contoso.com",
                 date(2026, 9, 12), "Devam Ediyor")
    s = tm.dataverse_satiri(g, {"ayse.yilmaz@contoso.com": "11111111-2222-3333-4444-555555555555"})
    assert s["ppa_ekip"] == 612000000 and s["ppa_kaynak"] == 612000003 and s["ppa_durum"] == 612000001
    assert s["ppa_sontarih"] == "2026-09-12"
    assert s["ppa_Sorumlu@odata.bind"] == "/systemusers(11111111-2222-3333-4444-555555555555)"
    assert "ppa_Sorumlu@odata.bind" not in tm.dataverse_satiri(g)  # kullanıcı bulunamazsa yalnız e-posta
