from ppa_tools import usage_metrics as um

OLCUM = {
    "ekip_buyuklugu": 10,
    "isler": {
        "talep_onay": {"once_dk": 20, "sonra_dk": 5},
        "sop_arama": {"once_dk": 10, "sonra_dk": 2},
        "bakim_kaydi": {"once_dk": 15, "sonra_dk": 5},
        "toplanti_aksiyon": {"once_dk": 30, "sonra_dk": 5},
    },
}


def hafta(**kw):
    temel = dict(hafta="2026-08-24", talep=4, ort_onay_saat=6.0, asistan_soru=50, kapsam_disi_oran=0.2,
                 faydali_oran=0.75, bakim_kaydi=6, aktif_kullanici=7, toplanti=2)
    temel.update(kw)
    return um.Hafta(**temel)


def test_kazanc_bilesenleri():
    k = um.haftalik_kazanc_dk(hafta(), OLCUM)
    assert k["talep"] == 4 * 15
    assert k["asistan"] == 50 * 0.8 * 0.75 * 8  # yalnız kapsam içi ve faydalı cevaplar
    assert k["bakim"] == 6 * 10
    assert k["toplanti"] == 2 * 25


def test_negatif_fark_sifirlanir():
    olcum = {**OLCUM, "isler": {**OLCUM["isler"], "talep_onay": {"once_dk": 5, "sonra_dk": 9}}}
    assert um.haftalik_kazanc_dk(hafta(), olcum)["talep"] == 0


def test_rapor_ve_kumulatif():
    r = um.rapor([hafta(hafta="2026-08-24"), hafta(hafta="2026-08-31", aktif_kullanici=9)], OLCUM)
    h1, h2 = r["haftalar"]
    assert h1["kazanc_saat"] == round((60 + 240 + 60 + 50) / 60, 1)
    assert h2["kumulatif_saat"] == round(2 * (410 / 60), 1)
    assert h2["benimseme_orani"] == 0.9
    assert "| 2026-08-31 | 9 | %90 |" in um.markdown(r)


def test_csv_okuma(tmp_path):
    yol = tmp_path / "m.csv"
    yol.write_text(
        "Title,Talep,OrtOnaySaat,AsistanSoru,KapsamDisiOran,FaydaliOran,BakimKaydi,AktifKullanici\n"
        "2026-08-31,3,4.5,40,0.1,0.8,5,8\n2026-08-24,2,7.0,20,0.3,0.6,2,4\n",
        encoding="utf-8",
    )
    haftalar = um.haftalari_oku(yol)
    assert [h.hafta for h in haftalar] == ["2026-08-24", "2026-08-31"]
    assert haftalar[1].toplanti == 0
