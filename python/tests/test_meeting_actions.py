from datetime import date
from pathlib import Path

from ppa_tools import meeting_actions as ma
from ppa_tools.rehber import Rehber
from ppa_tools.sheets import BellekSayfa

KOK = Path(__file__).resolve().parents[1]
REHBER = Rehber.csvden(KOK / "config" / "kisiler.csv")
NOTLAR = (KOK / "ornekler" / "toplanti-robotaksi-2026-08-20.md").read_text(encoding="utf-8")
TARIH = date(2026, 8, 20)

# Gemini'nin döndürmesi beklenen yanıtın bir örneği (+ kasıtlı hatalar)
SAHTE_YANIT = {
    "kararlar": [
        {"metin": "Eylül testlerinde yalnızca kapalı parkur kullanılacak",
         "kaynak_cumle": "Karar: Eylül testlerinde yalnızca kapalı parkur kullanılacak, açık yol testi Ekim'e ertelendi."},
        {"metin": "Haftalık senkron salı 14:00'e taşındı",
         "kaynak_cumle": "Karar: Haftalık senkron perşembe 10:00'dan salı 14:00'e taşınıyor."},
    ],
    "aksiyonlar": [
        {"baslik": "Gece sürüşü verisini ekleyip kalibrasyon raporunu paylaş", "sorumlu": "Ayşe",
         "son_tarih": "2026-08-24", "oncelik": "Normal",
         "kaynak_cumle": "Ayşe gece sürüşü verisini ekleyip raporu pazartesiye kadar paylaşacak."},
        {"baslik": "Sigorta poliçesi güncellemesini netleştir", "sorumlu": "Deniz",
         "son_tarih": "2026-08-31", "oncelik": "Normal",
         "kaynak_cumle": "Deniz sigorta poliçesi güncellemesini satın alma ile ay sonuna kadar netleştirecek."},
        {"baslik": "Başarısız regresyon senaryolarının kök neden analizini tamamla", "sorumlu": "Mehmet Kaya",
         "son_tarih": "2026-08-25", "oncelik": "Yüksek",
         "kaynak_cumle": "Mehmet Kaya başarısız senaryoların kök neden analizini 25 Ağustos'a kadar tamamlayacak, bu iş acil."},
        {"baslik": "Sensör füzyonu ortak log şeması taslağı hazırla", "sorumlu": "Burak",
         "son_tarih": None, "oncelik": "Normal",
         "kaynak_cumle": "Sensör füzyonu log formatı konusunda Burak ile PHY ekibi arasında ortak şema taslağı hazırlanacak."},
        # uydurma madde: notta yok
        {"baslik": "Yeni lidar sensörü satın al", "sorumlu": "Can", "son_tarih": "30.10.2026",
         "oncelik": "Normal", "kaynak_cumle": "Can yeni lidar sensörü siparişini verecek."},
    ],
}


class SahteLLM:
    def __init__(self, yanit):
        self.yanit = yanit
        self.istemler = []

    def json_uret(self, istem, sema):
        self.istemler.append(istem)
        assert sema is ma.YANIT_SEMASI
        return self.yanit


class SahteDataverse:
    def __init__(self):
        self.satirlar = []

    def toplu_upsert(self, varlik, anahtar, satirlar):
        self.satirlar.extend(satirlar)
        return len(self.satirlar)


def sonuc():
    return ma.analiz_et(NOTLAR, TARIH, "Robotaksi", "Robotaksi haftalık senkron", SahteLLM(SAHTE_YANIT), REHBER)


def test_istem_tarih_ve_notu_icerir():
    llm = SahteLLM(SAHTE_YANIT)
    ma.analiz_et(NOTLAR, TARIH, "Robotaksi", "x", llm, REHBER)
    istem = llm.istemler[0]
    assert "2026-08-20" in istem and "Perşembe" in istem and "Lidar kalibrasyonu" in istem
    assert "{notlar}" not in istem


def test_gecerli_maddeler_temiz_gecer():
    s = sonuc()
    assert len(s.kararlar) == 2 and not any(k.dogrulama_gerekli for k in s.kararlar)
    ayse = s.aksiyonlar[0]
    assert ayse.sorumlu_eposta == "ayse.yilmaz@contoso.com"
    assert ayse.son_tarih == date(2026, 8, 24) and not ayse.uyarilar
    assert s.aksiyonlar[2].oncelik == "Yüksek"


def test_eksik_tarih_uyari_vermez_ama_bos_kalir():
    burak = sonuc().aksiyonlar[3]
    assert burak.son_tarih is None and burak.uyarilar == []


def test_uydurma_madde_isaretlenir():
    can = sonuc().aksiyonlar[4]
    assert can.dogrulama_gerekli
    assert "kaynak cümle notta bulunamadı" in can.uyarilar
    assert any("tarih biçimi" in u for u in can.uyarilar)


def test_kaynak_cumle_kucuk_farklara_toleransli():
    assert ma.notta_geciyor_mu("ayse gece surusu verisini ekleyip raporu pazartesiye kadar paylasacak", NOTLAR)
    assert not ma.notta_geciyor_mu("Bütçe revizyonu onaylandı", NOTLAR)


def test_gorev_kimlikleri_kararli():
    a = [g.kaynak_id for g in ma.gorevlere_donustur(sonuc())]
    b = [g.kaynak_id for g in ma.gorevlere_donustur(sonuc())]
    assert a == b and len(set(a)) == len(a)


def test_dagitim_sheets_dataverse():
    sayfa, dv = BellekSayfa(), SahteDataverse()
    ozet = ma.dagit(sonuc(), sayfa=sayfa, dataverse=dv)
    assert ozet == {"sheets": 7, "dataverse": 7, "teams": 0}
    satir = sayfa.sayfalar["Aksiyonlar"][2]
    assert satir[3] == "aksiyon" and satir[5] == "ayse.yilmaz@contoso.com" and satir[6] == "2026-08-24"
    karar = next(r for r in dv.satirlar if r["ppa_karar"])
    assert karar["ppa_durum"] == 612000003 and karar["ppa_kaynak"] == 612000001


def test_teams_karti_bahsetme_ve_uyari():
    kart = ma.teams_karti(sonuc())
    metin = " ".join(b.get("text", "") for b in kart["body"])
    assert "<at>Ayşe</at>" in metin
    assert "1 madde kontrol bekliyor" in metin
    assert {e["mentioned"]["id"] for e in kart["msteams"]["entities"]} >= {"ayse.yilmaz@contoso.com"}
