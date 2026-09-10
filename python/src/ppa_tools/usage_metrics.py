"""Benimseme ve zaman kazancı raporu.

Girdi:
  - `KullanimMetrikleri` SharePoint listesinin CSV dışa aktarımı (haftalık, Power Automate yazar)
  - Zaman ölçümü dosyası: her iş için eski ve yeni süre (dakika). Değerler ekipte yapılan
    başlangıç ölçümünden (kısa anket + 1 haftalık gözlem) gelir.

Hesap muhafazakârdır:
  - Asistan sorularında yalnız kapsam içi VE \"Faydalı\" işaretlenen cevaplar zaman kazancı sayılır.
  - Talep ve bakım kayıtlarında işlem başına fark (eski − yeni) kullanılır.
  - Toplantı aksiyonlarında toplantı başına not çıkarma/dağıtma süresi farkı kullanılır.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Hafta:
    hafta: str
    talep: int
    ort_onay_saat: float
    asistan_soru: int
    kapsam_disi_oran: float
    faydali_oran: float
    bakim_kaydi: int
    aktif_kullanici: int
    toplanti: int = 0


def haftalari_oku(yol: str | Path) -> list[Hafta]:
    with Path(yol).open(encoding="utf-8-sig") as f:
        return sorted(
            (Hafta(
                hafta=r["Title"],
                talep=int(r["Talep"]),
                ort_onay_saat=float(r["OrtOnaySaat"]),
                asistan_soru=int(r["AsistanSoru"]),
                kapsam_disi_oran=float(r["KapsamDisiOran"]),
                faydali_oran=float(r["FaydaliOran"]),
                bakim_kaydi=int(r["BakimKaydi"]),
                aktif_kullanici=int(r["AktifKullanici"]),
                toplanti=int(r.get("Toplanti") or 0),
            ) for r in csv.DictReader(f)),
            key=lambda h: h.hafta,
        )


def olcumu_oku(yol: str | Path) -> dict:
    with Path(yol).open(encoding="utf-8") as f:
        return json.load(f)


def _fark(olcum: dict, is_adi: str) -> float:
    o = olcum["isler"][is_adi]
    return max(float(o["once_dk"]) - float(o["sonra_dk"]), 0.0)


def haftalik_kazanc_dk(h: Hafta, olcum: dict) -> dict[str, float]:
    faydali_cevap = h.asistan_soru * (1 - h.kapsam_disi_oran) * h.faydali_oran
    return {
        "talep": h.talep * _fark(olcum, "talep_onay"),
        "asistan": faydali_cevap * _fark(olcum, "sop_arama"),
        "bakim": h.bakim_kaydi * _fark(olcum, "bakim_kaydi"),
        "toplanti": h.toplanti * _fark(olcum, "toplanti_aksiyon"),
    }


def rapor(haftalar: list[Hafta], olcum: dict) -> dict:
    ekip = int(olcum["ekip_buyuklugu"])
    satirlar, kumulatif = [], 0.0
    for h in haftalar:
        k = haftalik_kazanc_dk(h, olcum)
        toplam_saat = sum(k.values()) / 60
        kumulatif += toplam_saat
        satirlar.append({
            "hafta": h.hafta,
            "aktif_kullanici": h.aktif_kullanici,
            "benimseme_orani": round(h.aktif_kullanici / ekip, 3) if ekip else None,
            "kazanc_saat": round(toplam_saat, 1),
            "kisi_basi_dk": round(toplam_saat * 60 / ekip, 1) if ekip else None,
            "kumulatif_saat": round(kumulatif, 1),
            **{f"{ad}_saat": round(dk / 60, 1) for ad, dk in k.items()},
            "faydali_oran": h.faydali_oran,
            "ort_onay_saat": h.ort_onay_saat,
        })
    son4 = satirlar[-4:]
    return {
        "ekip_buyuklugu": ekip,
        "haftalar": satirlar,
        "ozet": {
            "son4_ort_kazanc_saat": round(sum(s["kazanc_saat"] for s in son4) / len(son4), 1) if son4 else 0,
            "son4_ort_benimseme": round(sum(s["benimseme_orani"] or 0 for s in son4) / len(son4), 3) if son4 else 0,
            "toplam_kazanc_saat": round(kumulatif, 1),
        },
    }


def markdown(r: dict) -> str:
    o = r["ozet"]
    satirlar = [
        "# Benimseme ve Zaman Kazancı Raporu",
        "",
        f"- Ekip büyüklüğü: **{r['ekip_buyuklugu']}**",
        f"- Son 4 hafta ortalama haftalık kazanç: **{o['son4_ort_kazanc_saat']} saat**",
        f"- Son 4 hafta ortalama benimseme: **%{o['son4_ort_benimseme'] * 100:.0f}**",
        f"- Toplam kazanç: **{o['toplam_kazanc_saat']} saat**",
        "",
        "| Hafta | Aktif | Benimseme | Kazanç (sa) | Kişi başı (dk) | Talep | Asistan | Bakım | Toplantı |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in r["haftalar"]:
        satirlar.append(
            f"| {s['hafta']} | {s['aktif_kullanici']} | %{(s['benimseme_orani'] or 0) * 100:.0f} | {s['kazanc_saat']} | "
            f"{s['kisi_basi_dk']} | {s['talep_saat']} | {s['asistan_saat']} | {s['bakim_saat']} | {s['toplanti_saat']} |"
        )
    satirlar += ["", "_Hesap yöntemi: docs/benimseme.md_", ""]
    return "\n".join(satirlar)


def add_cli(alt) -> None:
    p = alt.add_parser("benimseme", help="Haftalık kullanım metriklerinden benimseme ve zaman kazancı raporu")
    p.add_argument("--metrikler", required=True, help="KullanimMetrikleri liste dışa aktarımı (CSV)")
    p.add_argument("--olcum", default="config/zaman_olcumu.json")
    p.add_argument("--cikti", default="output/benimseme.md")

    def calistir(a) -> int:
        r = rapor(haftalari_oku(a.metrikler), olcumu_oku(a.olcum))
        Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
        Path(a.cikti).write_text(markdown(r), encoding="utf-8")
        print(json.dumps(r["ozet"], ensure_ascii=False))
        print(f"Rapor: {a.cikti}")
        return 0

    p.set_defaults(func=calistir)
