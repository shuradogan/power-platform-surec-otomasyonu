# Power Platform ile Süreç Otomasyonu ve AI Asistanları

Kurum içi süreçleri (talep/onay, saha bakım kaydı, çok ekipli görev takibi) Microsoft Power Platform
üzerinde otomatikleştiren; SOP dokümanlarından kaynak göstererek cevap veren bir AI asistanı ve
Gemini ile toplantı notu analizi içeren proje.

**Teknolojiler:** Microsoft Copilot Studio · Power Apps (canvas) · Power Automate · Dataverse ·
SharePoint · Teams · Power BI (star schema, DAX) · Python · Gemini API · Google Sheets ·
React + FastAPI (karşılaştırma prototipi) · Microsoft 365 Developer sandbox

## Ne yapıyor?

| Bileşen | Klasör |
|---|---|
| **SOP Asistanı** – SOP ve prosedür dokümanlarından kaynak göstererek cevap verir; kapsam dışı soruları ilgili birime yönlendirir | [`copilot-studio/`](copilot-studio/) |
| **Akışlar** – Talep kaydı, onay, Teams bildirimi, son tarih hatırlatma ve eskalasyon, haftalık kullanım metrikleri | [`power-automate/`](power-automate/) |
| **Saha uygulaması** – Fotoğraflı arıza/bakım kaydı, QR ile ekipman, çevrimdışı kuyruk | [`power-apps/bakim-ariza-app/`](power-apps/bakim-ariza-app/) |
| **OT verisi** – Maden Güvenlik IoT sensör verisini salt okunur kaynak olarak alma, alarm ve duruş tespiti | [`python/src/ppa_tools/ot_ingest.py`](python/src/ppa_tools/ot_ingest.py) |
| **Güvenilirlik panosu** – Star schema, MTBF, MTTR, duruş, kullanılabilirlik, kayıtsız duruş | [`power-bi/`](power-bi/) |
| **Görev birleştirme** – Robotaksi (Sheets), PHY (Planner) ve TÜBİTAK (Excel) listelerini tek modele taşıma | [`python/src/ppa_tools/task_merge.py`](python/src/ppa_tools/task_merge.py) |
| **Toplantı aksiyonları** – Gemini ile karar/aksiyon çıkarımı, doğrulama, Sheets + Dataverse + Teams'e dağıtım | [`python/src/ppa_tools/meeting_actions.py`](python/src/ppa_tools/meeting_actions.py) |
| **Low-code vs. kod** – Bakım uygulamasının React + FastAPI versiyonu ve karşılaştırma | [`prototype/`](prototype/) |
| **Benimseme** – Eğitim, geri bildirim, haftalık zaman kazancı ölçümü, 5 dk demo, rehber, erişim ve veri saklama kuralları | [`docs/`](docs/) |

## Mimari

```mermaid
flowchart LR
    SP[(SharePoint<br/>SOP)] --> CS[Copilot Studio]
    CS <--> T[Teams]
    PA[Power App] --> DV[(Dataverse)]
    PAut[Power Automate] <--> DV
    PAut --> T
    IOT[Maden Güvenlik IoT] -->|salt okunur| PY[Python]
    PY --> DV
    PY <--> GEM[Gemini API]
    PY --> GS[(Google Sheets)]
    PY --> T
    DV --> PBI[Power BI]
    PY -->|star schema| PBI
```

Ayrıntı: [`docs/mimari.md`](docs/mimari.md)

## Hızlı başlangıç

```bash
# Python servisleri
cd python && pip install -e ".[tum]" && pytest
python -m ppa_tools sentetik --gun 30 --cikti output/sentetik
python -m ppa_tools ot-aktar --csv output/sentetik/ot_olcumler.csv --cikti output/ot
python -m ppa_tools star-schema --veri output/sentetik --ot output/ot --cikti output/powerbi

# Karşılaştırma prototipi
cd prototype/backend && pip install -r requirements.txt && uvicorn app.main:app --reload
cd prototype/frontend && npm install && npm run dev
```

Power Platform tarafı için: [`dataverse/schema.yaml`](dataverse/schema.yaml) ile tabloları oluşturun,
akışları ve topic'leri ilgili klasörlerdeki README adımlarıyla içe alın.

## Klasör yapısı

```
├── copilot-studio/     Ajan talimatları, bilgi kaynakları, topic YAML'ları, birim yönlendirme tablosu
├── dataverse/          Tablo şeması ve güvenlik rolleri
├── docs/               Mimari, demo, kullanıcı rehberi, erişim, veri saklama, benimseme
├── power-apps/         Canvas uygulama kaynak kodu (*.pa.yaml)
├── power-automate/     Akış tanımları (Logic Apps JSON)
├── power-bi/           DAX ölçüleri, tarih tablosu, Power Query, model açıklaması
├── prototype/          React + FastAPI karşılaştırma prototipi
└── python/             ppa-tools: OT aktarımı, star schema, görev birleştirme, Gemini, benimseme raporu
```

## Notlar

- Geliştirme Microsoft 365 Developer sandbox'ında yapıldı. Repodaki ekipman, sensör ve toplantı
  örnekleri **sentetik/kurgusaldır**; gerçek saha verisi veya kişi bilgisi içermez.
- Gizli bilgiler (`.env`, servis hesabı JSON) repoda tutulmaz; şablon: [`.env.example`](.env.example).
- Testler: `python/` → 46 test, `prototype/backend/` → 6 test. Gerçek API çağrısı yapmaz.
