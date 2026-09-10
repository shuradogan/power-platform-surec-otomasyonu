# ppa-tools (Python)

Power Platform tarafında low-code ile yapılamayan veya zorlaşan işler için yardımcı servisler.

## Kurulum

```bash
cd python
python -m venv .venv && source .venv/bin/activate
pip install -e ".[tum]"          # gemini + sheets + test
cp ../.env.example ../.env       # değerleri doldurun
pytest
```

## Komutlar

```bash
# Demo için sentetik veri (gerçek saha verisi DEĞİLDİR)
python -m ppa_tools sentetik --gun 30 --cikti output/sentetik

# OT verisini işle: alarm, duruş tespiti, saatlik özet
python -m ppa_tools ot-aktar --csv output/sentetik/ot_olcumler.csv --cikti output/ot

# Power BI için star schema CSV'leri + MTBF/MTTR çapraz kontrol tablosu
python -m ppa_tools star-schema --veri output/sentetik --ot output/ot --cikti output/powerbi

# Üç ekibin görev listelerini birleştir
python -m ppa_tools gorev-birlestir \
    --robotaksi ornekler/gorevler/robotaksi_sheets.csv \
    --phy ornekler/gorevler/phy_planner.csv \
    --tubitak ornekler/gorevler/tubitak_is_paketleri.csv

# Toplantı notundan karar/aksiyon çıkar (Gemini) ve dağıt
python -m ppa_tools toplanti ornekler/toplanti-robotaksi-2026-08-20.md \
    --tarih 2026-08-20 --ekip Robotaksi --dagit

# Benimseme ve haftalık zaman kazancı raporu
cp config/zaman_olcumu.ornek.json config/zaman_olcumu.json   # ölçüm değerlerini girin
python -m ppa_tools benimseme --metrikler KullanimMetrikleri.csv
```

## Modüller

| Modül | Açıklama |
|---|---|
| `ot_ingest.py` | Maden Güvenlik IoT ağ geçidinden salt okunur veri alma, eşik/alarm, duruş tespiti, saatlik özet |
| `star_schema.py` | Boyut/olgu tabloları, İstanbul saati, vardiya; DAX ile aynı MTBF/MTTR hesabı |
| `task_merge.py` | Robotaksi (Sheets), PHY (Planner), TÜBİTAK (Excel) görevlerini normalize eder, tekrarları birleştirir |
| `meeting_actions.py` | Gemini ile karar/aksiyon çıkarımı, doğrulama, Sheets + Dataverse + Teams dağıtımı |
| `usage_metrics.py` | Haftalık kullanım metriklerinden benimseme oranı ve zaman kazancı raporu |
| `rehber.py` | Serbest yazılmış isimleri ("Ayşe", "M. Kaya") e-postaya çözer |
| `dataverse.py` | Dataverse Web API istemcisi (client credentials, alternatif anahtarla upsert, 429 yeniden deneme) |
| `teams.py`, `sheets.py` | Teams Workflows webhook kartı, Google Sheets satır ekleme |
| `synthetic.py` | Demo/test için sentetik ekipman, sensör ve bakım kaydı üretimi |

## LLM çıktısına güvenmeme

`meeting_actions` Gemini'den JSON şemasıyla yanıt alır, ardından her maddeyi doğrular:
kaynak cümle notta gerçekten geçiyor mu, sorumlu rehberde var mı, tarih geçerli mi.
Şüpheli maddeler yazılır ama Teams kartında ⚠️ ile ayrıca gösterilir; böylece toplantı sahibi
dağıtımdan sonra 1 dakikada kontrol edebilir.

Testler gerçek API çağırmaz; `SahteLLM` ile çalışır.
