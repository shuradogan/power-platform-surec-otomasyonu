# ppa-tools (Python)

Power Platform tarafında low-code ile yapılamayan veya zorlaşan işler için yardımcı servisler.

## Kurulum

```bash
cd python
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example ../.env   # değerleri doldurun
pytest
```

## Komutlar

```bash
# Demo için sentetik veri (gerçek saha verisi DEĞİLDİR)
python -m ppa_tools sentetik --gun 30 --cikti output/sentetik

# OT verisini işle: alarm, duruş tespiti, saatlik özet
python -m ppa_tools ot-aktar --csv output/sentetik/ot_olcumler.csv --cikti output/ot

# Son 24 saati OT ağ geçidinden çek ve alarmlıları Dataverse'e yaz
python -m ppa_tools ot-aktar --api-saat 24 --dataverse
```

## Modüller

| Modül | Açıklama |
|---|---|
| `ot_ingest.py` | Maden Güvenlik IoT ağ geçidinden salt okunur veri alma, eşik/alarm, duruş tespiti, saatlik özet |
| `dataverse.py` | Dataverse Web API istemcisi (client credentials, alternatif anahtarla upsert, 429 yeniden deneme) |
| `synthetic.py` | Demo/test için sentetik ekipman, sensör ve bakım kaydı üretimi |
