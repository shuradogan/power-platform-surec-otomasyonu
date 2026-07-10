# Mimari

## Genel görünüm

```mermaid
flowchart LR
    subgraph M365["Microsoft 365 / Power Platform"]
        SP[(SharePoint<br/>SOP Kütüphanesi)]
        CS[Copilot Studio<br/>SOP Asistanı]
        PA[Power Apps<br/>Bakım Kaydı]
        PAut[Power Automate<br/>Akışlar]
        DV[(Dataverse)]
        T[Teams]
        PBI[Power BI<br/>MTBF / MTTR / Duruş]
    end

    subgraph OT["OT / Saha"]
        IOT[Maden Güvenlik IoT<br/>sensör ağ geçidi]
    end

    subgraph EXT["Dış servisler"]
        GEM[Gemini API]
        GS[(Google Sheets)]
    end

    PY[Python servisleri]

    SP -->|bilgi kaynağı| CS
    CS -->|kapsam dışı log| PAut
    T <--> CS
    PA --> DV
    PAut <--> DV
    PAut --> T
    IOT -->|salt okunur çekme| PY
    PY --> DV
    PY <--> GEM
    PY --> GS
    PY --> T
    DV --> PBI
```

## Bileşenler

| Bileşen | Görev | Veri |
|---|---|---|
| Copilot Studio | SOP/prosedür dokümanlarından kaynak göstererek cevap; kapsam dışı soruyu ilgili birime yönlendirme | SharePoint dokümanları, `ppa_asistanlog` |
| Power Automate | Talep kaydı, onay, Teams bildirimi, son tarih hatırlatma, kullanım metrikleri | `ppa_talep`, `ppa_gorev`, `ppa_asistanlog` |
| Power Apps (canvas) | Sahadan fotoğraflı arıza / bakım kaydı, çevrimdışı kuyruk | `ppa_bakimkaydi`, `ppa_ekipman` |
| Python | IoT sensör verisini OT kaynağı olarak alma, star schema üretimi, Gemini ile toplantı notu analizi, görev birleştirme | `ppa_sensorolcum`, `ppa_gorev` |
| Power BI | Star schema üzerinde MTBF, MTTR, duruş ve kullanılabilirlik | Dataverse + OT özetleri |
| React + FastAPI | Bakım uygulamasının kod versiyonu (karşılaştırma prototipi) | SQLite |

## Ortam stratejisi

- **Dev**: Microsoft 365 Developer sandbox, unmanaged çözüm, deneme verisi.
- **Test / Prod**: managed çözüm, ortam değişkenleri ve bağlantı referansları ile taşınır.
- DLP politikası: Dataverse, SharePoint, Teams, Approvals "Business" grubunda; HTTP bağlayıcısı yalnız entegrasyon ortamında.

## OT güvenliği

IoT verisi OT ağından **salt okunur** bir ağ geçidi üzerinden çekilir. Power Platform'dan OT ağına
yazma veya komut gönderme yoktur. Python servisi DMZ'deki ağ geçidine token ile bağlanır,
sonucu Dataverse'e uygulama kullanıcısı ile yazar.
