from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlmodel import Field, SQLModel


class Tur(str, Enum):
    ARIZA = "Arıza"
    PLANLI = "Planlı Bakım"
    KESTIRIMCI = "Kestirimci Bakım"
    KONTROL = "Kontrol"


class Durum(str, Enum):
    ACIK = "Açık"
    MUDAHALEDE = "Müdahalede"
    PARCA_BEKLIYOR = "Parça Bekliyor"
    KAPANDI = "Kapandı"


class Ekipman(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    kod: str = Field(index=True, unique=True, max_length=20)
    ad: str = Field(max_length=120)
    lokasyon: str = Field(default="", max_length=120)
    tip: str = Field(default="Diğer", max_length=40)
    kritiklik: str = Field(default="Orta", max_length=20)
    planli_gunluk_saat: float = 24


class BakimKaydiTemel(SQLModel):
    tur: Tur = Tur.ARIZA
    aciklama: str = Field(max_length=4000)
    enlem: float | None = None
    boylam: float | None = None


class BakimKaydi(BakimKaydiTemel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    kayit_no: str = Field(index=True, unique=True, max_length=20)
    ekipman_id: int = Field(foreign_key="ekipman.id", index=True)
    fotograf: str | None = None  # uploads/ altındaki dosya adı
    baslangic: datetime
    bitis: datetime | None = None
    durum: Durum = Field(default=Durum.ACIK, index=True)
    kaynak: str = "Prototip API"
    olusturan: str = "anonim"


class BakimKaydiOkuma(BakimKaydiTemel):
    id: int
    kayit_no: str
    ekipman_kodu: str
    ekipman_ad: str
    baslangic: datetime
    bitis: datetime | None
    durum: Durum
    durus_dk: float | None
    fotograf_url: str | None


class DurumGuncelle(SQLModel):
    durum: Durum


class EkipmanMetrik(SQLModel):
    ekipman_kodu: str
    ekipman_ad: str
    ariza: int
    planli_saat: float
    durus_saat: float
    mtbf_saat: float | None
    mttr_saat: float | None
    kullanilabilirlik: float | None
