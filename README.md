# Power Platform ile Süreç Otomasyonu ve AI Asistanları

Kurum içi süreçleri (talep/onay, saha bakım kaydı, görev takibi) Microsoft Power Platform üzerinde
otomatikleştiren ve SOP dokümanlarından kaynak göstererek cevap veren bir AI asistanı içeren proje.

> Durum: iskelet. Dataverse veri modeli ve mimari taslağı hazır; modüller sırayla eklenecek.

## Kapsam

- Copilot Studio: SOP / prosedür asistanı
- Power Automate: talep, onay, bildirim ve hatırlatma akışları
- Power Apps (canvas): fotoğraflı arıza / bakım kaydı
- Power BI: MTBF, MTTR ve duruş panosu
- Python: IoT (OT) veri aktarımı, Gemini ile toplantı notu analizi
- React + FastAPI: low-code karşılaştırma prototipi

## Klasörler

```
dataverse/   Tablo şeması ve güvenlik rolleri
docs/        Mimari ve süreç dokümanları
```

Ayrıntılar için `docs/mimari.md`.
