# Low-code vs. Kod: Bakım Uygulaması Karşılaştırması

Aynı uygulama iki kez yapıldı: Power Apps canvas + Dataverse ve React + FastAPI + SQLite.
Kod versiyonu AI kodlama asistanı ile bir günde prototiplendi.

## Kapsam eşitliği

| Özellik | Power App | React + FastAPI |
|---|---|---|
| Fotoğraflı kayıt | ✅ `AddMediaWithImage` | ✅ `<input capture>` + istemcide küçültme |
| QR ile ekipman seçimi | ✅ Barcode reader kontrolü | ❌ (ek kütüphane gerekir) |
| Konum | ✅ `Location` | ✅ Geolocation API |
| Çevrimdışı kuyruk | ✅ `SaveData` / `LoadData` | ✅ localStorage |
| Durum güncelleme / kapatma | ✅ | ✅ |
| MTBF / MTTR | Power BI'da | ✅ API ucu |
| Kimlik doğrulama, rol bazlı yetki | ✅ Entra ID + Dataverse güvenlik rolleri (hazır) | ❌ yazılmadı |
| Teams bildirimi | ✅ Power Automate akışı | ❌ yazılmadı |
| Denetim kaydı (audit) | ✅ Dataverse auditing (ayar) | ❌ yazılmadı |
| Otomatik test | ❌ (Test Studio sınırlı) | ✅ pytest, 6 test |

## Boyut (bu repodaki kaynak)

| | Satır |
|---|---|
| Power Apps YAML (formüller + kontrol özellikleri) | ~500 |
| FastAPI backend (`app/`) | ~330 |
| React frontend (`src/`, CSS dahil) | ~560 |
| Backend testleri | ~95 |

Power Apps YAML satırlarının büyük kısmı kontrol yerleşimi (X, Y, Width…); iş mantığı
`Patch`, `Filter` ve çevrimdışı kuyruk formüllerinden ibaret.

## Gözlemler

**Kodun güçlü olduğu yerler**
- Tam kontrol: arayüz, fotoğraf sıkıştırma, API tasarımı istenildiği gibi.
- Lisans maliyeti yok; Dataverse kullanan Power App, kullanıcı başına Premium lisans gerektirir.
- Sürüm kontrolü, kod incelemesi ve otomatik test doğal akışın parçası.
- AI asistanla ilk sürüme ulaşmak çok hızlı.

**Low-code'un güçlü olduğu yerler**
- Kimlik doğrulama, yetki, denetim, yedekleme, mobil istemci ve Teams entegrasyonu **hazır**.
  Kod versiyonunda bunların her biri ayrı iş ve ayrı bakım yükü.
- Uygulamayı ekipteki teknik olmayan biri de küçük değişikliklerle sürdürebiliyor.
- Kurumsal yönetişim: DLP politikaları, ortam ayrımı, CoE araçlarıyla envanter.
- Barındırma, ölçekleme, güvenlik yamaları platformun sorumluluğunda.

**Asıl maliyet "ilk gün" değil "ikinci yıl"**
Prototip bir günde çıktı, ancak üretim seviyesine (SSO, roller, bildirim, izleme, yedek,
güvenlik testleri) taşımak ve yıllarca bakımını yapmak, BT ekibi olmayan bir saha
operasyonu için asıl maliyet kalemi.

## Karar

| Durum | Öneri |
|---|---|
| Kurum içi, M365 kullanan ekip, süreç sık değişiyor | **Power Platform** |
| Çok sayıda dış kullanıcı, lisans maliyeti belirleyici | Kod |
| Özel donanım/arayüz ihtiyacı, yüksek veri hacmi | Kod veya hibrit |
| Karmaşık hesaplama / ML / LLM | **Hibrit**: Power Platform + Python servisleri (bu projedeki yaklaşım) |

Bu proje için Power App ana uygulama olarak kaldı; Python yalnız low-code'un zorlandığı
yerlerde (OT verisi işleme, Gemini ile metin analizi, çok kaynaklı görev birleştirme) kullanıldı.
