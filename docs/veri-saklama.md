# Veri Saklama Kuralları

Bu kurallar proje kapsamındaki veriler için önerilen saklama sürelerini ve silme yöntemlerini tanımlar.
Kişisel veri içeren kalemler KVKK kapsamında değerlendirilmiş, nihai süreler kurumun
**kişisel veri saklama ve imha politikası** ve hukuk birimi onayı ile kesinleştirilir.

## Saklama tablosu

| Veri | Yer | Kişisel veri | Saklama | Süre sonunda |
|---|---|---|---|---|
| Bakım kaydı (metin, zaman, ekipman) | Dataverse `ppa_bakimkaydi` | Kaydı giren kişi | 5 yıl (ekipman ömrü boyunca bakım geçmişi gerekir) | Arşiv tablosuna taşınır, kişi alanı anonimleştirilir |
| Bakım fotoğrafı | Dataverse görüntü sütunu | Fotoğrafta kişi görünebilir | 2 yıl | Fotoğraf silinir, kayıt kalır |
| Konum (enlem/boylam) | Dataverse | Evet (kayıt anı konumu) | 1 yıl | Alan boşaltılır |
| Ham sensör ölçümü | Dataverse `ppa_sensorolcum` | Hayır | 90 gün | Silinir (toplu silme işi) |
| Saatlik sensör özeti, duruş olayları | Power BI kaynak klasörü | Hayır | 5 yıl | Silinir |
| Talep ve onay geçmişi | Dataverse `ppa_talep`, Approvals | Talep eden, onaylayan | 3 yıl | Silinir |
| Görevler | Dataverse `ppa_gorev` | Sorumlu | Proje bitişi + 2 yıl (TÜBİTAK projelerinde destek sözleşmesindeki süre esas alınır) | Silinir |
| Toplantı notu (ham metin) | Python sunucusunda geçici | Evet | **Kalıcı saklanmaz**; işlem sonrası silinir | – |
| Asistan kullanım kaydı | Dataverse `ppa_asistanlog` | Hayır (soru 200 karaktere kısaltılır, e-posta maskelenir) | 180 gün | Silinir |
| Copilot Studio konuşma dökümü | Dataverse (platform) | Evet | 30 gün (platform ayarı) | Platform siler |
| Haftalık kullanım metrikleri | SharePoint listesi | Hayır (toplu sayılar) | Süresiz | – |

## Uygulama

- **Toplu silme işleri:** Dataverse *Bulk Delete* ile haftalık (sensör ölçümü, asistan log) ve aylık (diğerleri) zamanlanır.
- **Fotoğraf/konum temizliği:** Aylık çalışan Power Automate akışı, süresi dolan kayıtlarda ilgili alanları boşaltır.
- **Denetim:** Dataverse denetim kaydı `ppa_bakimkaydi` ve `ppa_talep` için açık; denetim kayıtları 1 yıl tutulur.

## Dış servisler (Gemini API, Google Sheets)

- Toplantı notları Gemini API'ye gönderilmeden önce kontrol edilir: **kişisel veri, müşteri bilgisi,
  ticari sır içeren notlar gönderilmez.** Notlarda yalnız ad-soyad ve iş bilgisi bulunur.
- API anahtarının bağlı olduğu hesabın veri kullanım koşulları (eğitimde kullanım vb.) kurum BT güvenliği
  tarafından gözden geçirilir; ücretsiz katman kurum verisi için kullanılmaz.
- Google Sheets'e yalnız aksiyon başlığı, sorumlu e-postası ve tarih yazılır; not metni yazılmaz.

## OT verisi

- OT ağından yalnız okunur; Power Platform'dan OT'ye yazma yoktur.
- Sensör verisi kişisel veri içermez; ancak maden güvenliği açısından kritik olduğu için
  ham veri yalnız Bakım Planlayıcı ve Entegrasyon rollerine açıktır.
- Gaz ölçümleri bu sistemde **izleme ve raporlama** amaçlıdır; yasal kayıt ve alarm yönetimi
  Maden Güvenlik IoT sisteminin kendisinde kalır.
