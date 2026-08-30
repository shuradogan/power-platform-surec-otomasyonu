from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from app import db, main
from app.models import BakimKaydi, Durum, Ekipman, Tur

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")


@pytest.fixture()
def istemci(tmp_path, monkeypatch):
    motor = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(motor)
    db.tablolari_olustur(motor)
    monkeypatch.setattr(main, "YUKLEME_KLASORU", tmp_path)
    monkeypatch.setattr(main, "tablolari_olustur", lambda: None)

    def oturum():
        with Session(motor) as s:
            yield s

    main.app.dependency_overrides[db.oturum] = oturum
    with TestClient(main.app) as c:
        c.motor = motor
        yield c
    main.app.dependency_overrides.clear()


def test_ekipmanlar_tohumlanir(istemci):
    r = istemci.get("/api/ekipmanlar")
    assert r.status_code == 200
    assert [e["kod"] for e in r.json()][:2] == ["FAN-01", "KMP-01"]


def test_fotografli_kayit_olustur_ve_getir(istemci):
    r = istemci.post(
        "/api/kayitlar",
        data={"ekipman_kodu": "KNV-01", "tur": "Arıza", "aciklama": "Tambur rulmanından ses geliyor"},
        files={"fotograf": ("foto.png", PNG, "image/png")},
    )
    assert r.status_code == 201, r.text
    k = r.json()
    assert k["kayit_no"].startswith("BK-") and k["kayit_no"].endswith("-00001")
    assert k["durum"] == "Açık" and k["ekipman_ad"] == "Ana Konveyör"
    f = istemci.get(k["fotograf_url"])
    assert f.status_code == 200 and f.content == PNG


def test_gecersiz_girdiler(istemci):
    assert istemci.post("/api/kayitlar", data={"ekipman_kodu": "YOK-99", "aciklama": "açıklama"}).status_code == 404
    assert istemci.post("/api/kayitlar", data={"ekipman_kodu": "KNV-01", "aciklama": "kısa"}).status_code == 422
    r = istemci.post("/api/kayitlar", data={"ekipman_kodu": "KNV-01", "aciklama": "pdf yüklemesi"},
                     files={"fotograf": ("x.pdf", b"%PDF", "application/pdf")})
    assert r.status_code == 415


def test_kapatma_bitis_yazar_ve_tekrar_guncellenemez(istemci):
    k = istemci.post("/api/kayitlar", data={"ekipman_kodu": "PMP-01", "aciklama": "Salmastra kaçağı"}).json()
    r = istemci.patch(f"/api/kayitlar/{k['id']}", json={"durum": "Kapandı"})
    assert r.status_code == 200 and r.json()["bitis"] is not None and r.json()["durus_dk"] is not None
    assert istemci.patch(f"/api/kayitlar/{k['id']}", json={"durum": "Açık"}).status_code == 409


def test_filtre_ve_arama(istemci):
    for kod in ["KNV-01", "KNV-02", "FAN-01"]:
        istemci.post("/api/kayitlar", data={"ekipman_kodu": kod, "aciklama": f"{kod} kontrol notu"})
    assert len(istemci.get("/api/kayitlar", params={"ara": "knv"}).json()) == 2
    assert len(istemci.get("/api/kayitlar", params={"durum": "Kapandı"}).json()) == 0


def test_mtbf_mttr(istemci):
    simdi = main.simdi()
    with Session(istemci.motor) as s:
        knv = s.exec(select(Ekipman).where(Ekipman.kod == "KNV-01")).one()
        for i, (gun_once, sure_sa, tur) in enumerate([(10, 2, Tur.ARIZA), (5, 1, Tur.ARIZA), (3, 3, Tur.PLANLI)]):
            bas = simdi - timedelta(days=gun_once)
            s.add(BakimKaydi(kayit_no=f"T-{i}", ekipman_id=knv.id, tur=tur, aciklama="test kaydı",
                             baslangic=bas, bitis=bas + timedelta(hours=sure_sa), durum=Durum.KAPANDI))
        # pencere dışında kalan arıza sayılmaz
        bas = simdi - timedelta(days=45)
        s.add(BakimKaydi(kayit_no="T-eski", ekipman_id=knv.id, tur=Tur.ARIZA, aciklama="eski arıza",
                         baslangic=bas, bitis=bas + timedelta(hours=5), durum=Durum.KAPANDI))
        s.commit()
    m = {x["ekipman_kodu"]: x for x in istemci.get("/api/metrikler", params={"gun": 30}).json()}["KNV-01"]
    # planlı 30 × 24 = 720 sa, duruş 2 + 1 + 3 = 6 sa, 2 arıza (3 sa)
    assert m["planli_saat"] == 720 and m["durus_saat"] == 6 and m["ariza"] == 2
    assert m["mtbf_saat"] == 357.0
    assert m["mttr_saat"] == 1.5
    assert m["kullanilabilirlik"] == round(714 / 720, 4)
