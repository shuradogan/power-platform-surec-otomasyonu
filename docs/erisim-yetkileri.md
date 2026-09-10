# Erişim Yetkileri

İlke: **en az yetki**. Yetkiler kişiye değil, Entra ID güvenlik gruplarına verilir;
gruba ekleme/çıkarma ekip liderinin talebi ve BT onayıyla yapılır.

## Gruplar ve roller

| Entra ID grubu | Dataverse güvenlik rolü | Kimler |
|---|---|---|
| `SG-PPA-Saha` | PPA Saha Teknisyeni | Bakım teknisyenleri, vardiya ustaları |
| `SG-PPA-BakimPlan` | PPA Bakım Planlayıcı | Bakım planlama, bakım şefi |
| `SG-PPA-Ekipler` | PPA Ekip Üyesi | Robotaksi, PHY, TÜBİTAK proje ekipleri |
| `SG-PPA-Onay` | PPA Onaylayıcı | Talep onaylayan yöneticiler |
| `SG-PPA-Yonetim` | Basic + rapor görüntüleme | Bölüm yöneticileri |
| *(uygulama kullanıcısı)* | PPA Entegrasyon | Python servisleri, akışlar |
| `SG-PPA-Yapici` | System Customizer (yalnız Dev) | Uygulama geliştiricileri |

## Yetki matrisi

C = oluştur, R = oku, W = güncelle, D = sil · Kapsam: K = kendi, B = iş birimi, O = tüm kurum

| Tablo | Saha | Bakım Planlayıcı | Ekip Üyesi | Onaylayıcı | Entegrasyon |
|---|---|---|---|---|---|
| Ekipman | R(O) | CRW(O) | – | – | R(O) |
| Bakım Kaydı | C(K) R(B) W(K) | CRW(O), atama | – | – | R(O) |
| Talep | C(K) R(K) | C(K) R(K) | C(K) R(K) W(K) | R(B) W(B) | – |
| Görev | – | – | C(K) R(B) W(K) | – | CRW(O) |
| Sensör Ölçümü | – | R(O) | – | – | CRW(O) |
| Asistan Log | – | – | – | – | C(O) R(O) |

**Silme (D) hiçbir role verilmez.** Hatalı kayıtlar "Kapandı + HATALI" ile işaretlenir, silme
yalnız Dataverse yöneticisi tarafından ve denetim kaydıyla yapılır.

## Diğer kaynaklar

| Kaynak | Erişim |
|---|---|
| SharePoint `SOP-Kutuphanesi` | Herkes: Okuma · Kalite birimi: Düzenleme. Asistan, kullanıcının **kendi** SharePoint yetkisiyle arar; göremediği dokümandan cevap almaz. |
| SharePoint `BirimYonlendirme` listesi | Okuma: akış bağlantısı · Düzenleme: süreç sahibi |
| SharePoint `KullanimMetrikleri` listesi | Okuma: `SG-PPA-Yonetim` · Yazma: yalnız akış |
| Power BI çalışma alanı | Görüntüleyici: `SG-PPA-Yonetim`, `SG-PPA-BakimPlan` · Katkıda bulunan: geliştiriciler. Ekipman/lokasyon bazlı RLS gerekirse `DimEkipman[Lokasyon]` üzerinden. |
| Google Sheets (Robotaksi) | Servis hesabına yalnız ilgili tabloda "Düzenleyici"; tablo kurum dışına paylaşılmaz. |
| Gemini API anahtarı | Yalnız entegrasyon sunucusunun ortam değişkeninde; repoda veya akışta tutulmaz. |
| OT ağ geçidi token'ı | Salt okunur kapsam; 90 günde bir yenilenir. |

## Ortamlar

| Ortam | Kim erişir | Not |
|---|---|---|
| Dev (Developer sandbox) | `SG-PPA-Yapici` | Gerçek kişisel veri yok; sentetik veri kullanılır |
| Test | Yapıcılar + pilot kullanıcılar | Managed çözüm |
| Prod | Rol gruplarına göre | Değişiklik yalnız çözüm dağıtımıyla; doğrudan düzenleme kapalı |

## Erişim gözden geçirme

- **Üç ayda bir:** Ekip liderleri grup üyeliklerini onaylar (Entra ID Access Reviews).
- **İşten ayrılma / rol değişimi:** İK süreciyle gruptan otomatik çıkarma.
- **Uygulama kullanıcısı gizli anahtarı:** 6 ayda bir yenilenir.
