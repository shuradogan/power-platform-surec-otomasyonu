import os
from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine, select

from app.models import Ekipman

DB_URL = os.environ.get("DB_URL", "sqlite:///./bakim.db")
engine = create_engine(DB_URL, connect_args={"check_same_thread": False} if DB_URL.startswith("sqlite") else {})

BASLANGIC_EKIPMANLARI = [
    Ekipman(kod="KNV-01", ad="Ana Konveyör", lokasyon="Galeri-1", tip="Konveyör", kritiklik="Kritik"),
    Ekipman(kod="KNV-02", ad="Tali Konveyör", lokasyon="Galeri-2", tip="Konveyör", kritiklik="Yüksek", planli_gunluk_saat=16),
    Ekipman(kod="PMP-01", ad="Drenaj Pompası", lokasyon="Kuyu Dibi", tip="Pompa", kritiklik="Kritik"),
    Ekipman(kod="FAN-01", ad="Ana Havalandırma Fanı", lokasyon="Yüzey", tip="Fan", kritiklik="Kritik"),
    Ekipman(kod="KMP-01", ad="Hava Kompresörü", lokasyon="Yüzey", tip="Kompresör", kritiklik="Orta", planli_gunluk_saat=16),
    Ekipman(kod="KRC-01", ad="Çeneli Kırıcı", lokasyon="Hazırlama", tip="Kırıcı", kritiklik="Yüksek", planli_gunluk_saat=16),
]


def tablolari_olustur(eng=engine) -> None:
    SQLModel.metadata.create_all(eng)
    with Session(eng) as s:
        if s.exec(select(Ekipman)).first() is None:
            s.add_all(Ekipman.model_validate(e.model_dump()) for e in BASLANGIC_EKIPMANLARI)
            s.commit()


def oturum() -> Iterator[Session]:
    with Session(engine) as s:
        yield s
