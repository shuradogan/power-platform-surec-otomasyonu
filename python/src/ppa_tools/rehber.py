"""Kişi rehberi: serbest yazılmış isimleri (\"Ayşe\", \"A. Yılmaz\", \"ayse.y\") e-postaya çözer."""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

_TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def normalize(metin: str) -> str:
    """Türkçe karakterleri sadeleştirir, küçük harf, tek boşluk."""
    m = (metin or "").translate(_TR)
    m = unicodedata.normalize("NFKD", m).encode("ascii", "ignore").decode()
    m = re.sub(r"[^a-z0-9@. ]+", " ", m.lower())
    return re.sub(r"\s+", " ", m).strip()


@dataclass
class Kisi:
    ad_soyad: str
    eposta: str
    ekip: str = ""
    takma_adlar: list[str] = field(default_factory=list)


class Rehber:
    def __init__(self, kisiler: list[Kisi]):
        self.kisiler = kisiler
        self._dizin: dict[str, Kisi] = {}
        for k in kisiler:
            ad, *_, soyad = k.ad_soyad.split() if " " in k.ad_soyad else (k.ad_soyad, k.ad_soyad)
            adaylar = {k.ad_soyad, k.eposta, k.eposta.split("@")[0], f"{ad[0]}. {soyad}", *k.takma_adlar}
            for a in adaylar:
                self._dizin.setdefault(normalize(a), k)
        # yalnız ad ile eşleşme: ad tekilse
        adlar: dict[str, list[Kisi]] = {}
        for k in kisiler:
            adlar.setdefault(normalize(k.ad_soyad.split()[0]), []).append(k)
        for ad, liste in adlar.items():
            if len(liste) == 1:
                self._dizin.setdefault(ad, liste[0])

    @classmethod
    def csvden(cls, yol: str | Path) -> "Rehber":
        with Path(yol).open(encoding="utf-8") as f:
            return cls([
                Kisi(r["ad_soyad"], r["eposta"], r.get("ekip", ""),
                     [t.strip() for t in (r.get("takma_adlar") or "").split(";") if t.strip()])
                for r in csv.DictReader(f)
            ])

    def bul(self, ad: str | None) -> Kisi | None:
        if not ad:
            return None
        return self._dizin.get(normalize(ad))
