"""Bakım & Arıza Kaydı – kod versiyonu (React + FastAPI karşılaştırma prototipi).

Power App ile aynı kapsam: fotoğraflı kayıt, durum güncelleme, MTBF/MTTR.
Çalıştırma: uvicorn app.main:app --reload
"""

from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlmodel import Session, col, func, or_, select

from app import metrics
from app.db import oturum, tablolari_olustur
from app.models import (BakimKaydi, BakimKaydiOkuma, Durum, DurumGuncelle, Ekipman, EkipmanMetrik, Tur)

YUKLEME_KLASORU = Path(os.environ.get("UPLOAD_DIR", "uploads"))
IZINLI_TURLER = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
AZAMI_BOYUT = 10 * 1024 * 1024

OturumDep = Annotated[Session, Depends(oturum)]


@asynccontextmanager
async def yasam_dongusu(_: FastAPI):
    YUKLEME_KLASORU.mkdir(parents=True, exist_ok=True)
    tablolari_olustur()
    yield


app = FastAPI(title="Bakım & Arıza Kaydı API", version="0.1.0", lifespan=yasam_dongusu)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def simdi() -> datetime:
    return datetime.now(timezone.utc)


def utc(z: datetime) -> datetime:
    """Saat dilimi olmayan değerleri UTC kabul eder (SQLite eski sürümlerde naive döndürür)."""
    return z.replace(tzinfo=timezone.utc) if z.tzinfo is None else z.astimezone(timezone.utc)


def _okuma(k: BakimKaydi, e: Ekipman) -> BakimKaydiOkuma:
    return BakimKaydiOkuma(
        **k.model_dump(include={"id", "kayit_no", "tur", "aciklama", "enlem", "boylam", "baslangic", "bitis", "durum"}),
        ekipman_kodu=e.kod,
        ekipman_ad=e.ad,
        durus_dk=round((utc(k.bitis) - utc(k.baslangic)).total_seconds() / 60, 1) if k.bitis else None,
        fotograf_url=f"/api/kayitlar/{k.id}/fotograf" if k.fotograf else None,
    )


def _kayit_no(s: Session, zaman: datetime) -> str:
    onek = f"BK-{zaman:%y%m}-"
    adet = s.exec(select(func.count()).select_from(BakimKaydi).where(col(BakimKaydi.kayit_no).startswith(onek))).one()
    return f"{onek}{adet + 1:05d}"


@app.get("/api/saglik")
def saglik() -> dict:
    return {"durum": "ok"}


@app.get("/api/ekipmanlar", response_model=list[Ekipman])
def ekipmanlar(s: OturumDep):
    return s.exec(select(Ekipman).order_by(Ekipman.kod)).all()


@app.get("/api/kayitlar", response_model=list[BakimKaydiOkuma])
def kayitlar(s: OturumDep, durum: Durum | None = None, ara: str | None = Query(None, max_length=50),
             limit: int = Query(100, le=500)):
    q = select(BakimKaydi, Ekipman).join(Ekipman)
    if durum:
        q = q.where(BakimKaydi.durum == durum)
    if ara:
        q = q.where(or_(col(BakimKaydi.kayit_no).startswith(ara), col(Ekipman.kod).startswith(ara.upper())))
    q = q.order_by(col(BakimKaydi.baslangic).desc()).limit(limit)
    return [_okuma(k, e) for k, e in s.exec(q).all()]


@app.post("/api/kayitlar", response_model=BakimKaydiOkuma, status_code=201)
async def kayit_olustur(
    s: OturumDep,
    ekipman_kodu: Annotated[str, Form()],
    aciklama: Annotated[str, Form(min_length=5, max_length=4000)],
    tur: Annotated[Tur, Form()] = Tur.ARIZA,
    enlem: Annotated[float | None, Form()] = None,
    boylam: Annotated[float | None, Form()] = None,
    baslangic: Annotated[datetime | None, Form()] = None,  # çevrimdışı kuyruktan gelen kayıtlar için
    fotograf: Annotated[UploadFile | None, File()] = None,
):
    e = s.exec(select(Ekipman).where(Ekipman.kod == ekipman_kodu)).first()
    if not e:
        raise HTTPException(404, f"Ekipman bulunamadı: {ekipman_kodu}")

    dosya_adi = None
    if fotograf and fotograf.filename:
        uzanti = IZINLI_TURLER.get(fotograf.content_type or "")
        if not uzanti:
            raise HTTPException(415, "Yalnız JPEG, PNG veya WEBP yüklenebilir")
        icerik = await fotograf.read()
        if len(icerik) > AZAMI_BOYUT:
            raise HTTPException(413, "Fotoğraf 10 MB'tan büyük olamaz")
        dosya_adi = f"{uuid.uuid4().hex}{uzanti}"
        (YUKLEME_KLASORU / dosya_adi).write_bytes(icerik)

    zaman = utc(baslangic) if baslangic else simdi()
    k = BakimKaydi(
        kayit_no=_kayit_no(s, zaman), ekipman_id=e.id, tur=tur, aciklama=aciklama.strip(),
        enlem=enlem, boylam=boylam, baslangic=zaman, fotograf=dosya_adi,
    )
    s.add(k)
    s.commit()
    s.refresh(k)
    return _okuma(k, e)


@app.get("/api/kayitlar/{kayit_id}", response_model=BakimKaydiOkuma)
def kayit(kayit_id: int, s: OturumDep):
    k = s.get(BakimKaydi, kayit_id)
    if not k:
        raise HTTPException(404, "Kayıt bulunamadı")
    return _okuma(k, s.get(Ekipman, k.ekipman_id))


@app.patch("/api/kayitlar/{kayit_id}", response_model=BakimKaydiOkuma)
def durum_guncelle(kayit_id: int, g: DurumGuncelle, s: OturumDep):
    k = s.get(BakimKaydi, kayit_id)
    if not k:
        raise HTTPException(404, "Kayıt bulunamadı")
    if k.durum == Durum.KAPANDI:
        raise HTTPException(409, "Kapanmış kayıt güncellenemez")
    k.durum = g.durum
    if g.durum == Durum.KAPANDI:
        k.bitis = simdi()
    s.add(k)
    s.commit()
    s.refresh(k)
    return _okuma(k, s.get(Ekipman, k.ekipman_id))


@app.get("/api/kayitlar/{kayit_id}/fotograf")
def fotograf(kayit_id: int, s: OturumDep):
    k = s.get(BakimKaydi, kayit_id)
    if not k or not k.fotograf:
        raise HTTPException(404, "Fotoğraf yok")
    return FileResponse(YUKLEME_KLASORU / Path(k.fotograf).name)


@app.get("/api/metrikler", response_model=list[EkipmanMetrik])
def metrikler(s: OturumDep, gun: int = Query(30, ge=1, le=365)):
    return metrics.hesapla(
        list(s.exec(select(Ekipman).order_by(Ekipman.kod)).all()),
        list(s.exec(select(BakimKaydi)).all()),
        simdi(),
        gun,
    )
