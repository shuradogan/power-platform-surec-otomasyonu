# 5 Dakikalık Demo Senaryosu

**Hedef kitle:** Bölüm yöneticileri ve ekip liderleri (teknik olmayan)
**Mesaj:** "Aynı işi daha az adımla, kaybolmadan ve ölçülebilir şekilde yapıyoruz."

Hazırlık: Teams açık, telefonda Power App açık, Power BI raporu ayrı sekmede,
sandbox'ta 2 açık arıza ve 1 onay bekleyen talep hazır.

| Süre | Bölüm | Ekranda | Söylenecek |
|---|---|---|---|
| 0:00–0:30 | Sorun | Tek slayt: dağınık Excel, e-posta, WhatsApp ekran görüntüleri | "Bir arıza kaydı bugün 3 farklı yere yazılıyor, prosedür arayan biri ortalama birkaç klasör geziyor." |
| 0:30–1:30 | SOP Asistanı | Teams → asistana "Kapalı alanda çalışma izni nasıl alınır?" | Cevabın sonundaki **kaynak doküman ve revizyon** satırını göster. Ardından "Maaşım ne zaman yatar?" → İK'ya yönlendirme kartı. |
| 1:30–2:45 | Saha kaydı | Telefonda Power App → QR okut → fotoğraf çek → kaydet | Kayıt düşer düşmez Teams bakım kanalına gelen kartı göster. Uçak modunda kayıt girip senkronizasyonu göster (vakit varsa). |
| 2:45–3:30 | Talep & onay | Talep oluştur → yöneticinin Teams'ine onay kartı → onayla | "Kimseye 'onayladın mı' diye sormak gerekmiyor; sonuç talep edene otomatik gidiyor." |
| 3:30–4:15 | Toplantı aksiyonları | Toplantı notu → komut → Teams'e gelen karar/aksiyon kartı, Sheets satırları | Sorumluların etiketlendiğini ve ⚠️ ile işaretlenen kontrol maddesini göster. |
| 4:15–5:00 | Ölçüm | Power BI: MTBF/MTTR kartları, duruş Pareto'su, benimseme sayfası | "Haftalık zaman kazancını tahmin değil, kullanım kaydı + başlangıç ölçümü ile hesaplıyoruz." |

## Olası sorular

- **"Asistan yanlış cevap verirse?"** – Yalnız SOP kütüphanesinden cevap veriyor, kaynak göstermiyorsa
  cevap vermiyor. Her cevapta 👍/👎 var; 👎 alan sorular haftalık raporda doküman ekibine gidiyor.
- **"Verilerimiz nereye gidiyor?"** – Tümü kurum tenant'ında (Dataverse/SharePoint). Toplantı notu analizi
  için Gemini API kullanılıyor; bu yüzden kişisel veri içeren notlar gönderilmiyor (bkz. `veri-saklama.md`).
- **"Saha internet yoksa?"** – Uygulama kaydı cihazda tutuyor, bağlantı gelince gönderiyor.
- **"Maliyet?"** – Dataverse kullanan uygulamalar Premium lisans gerektirir; pilot Developer sandbox'ta yapıldı.

## Demo sonrası

- Kayıt linki ve 1 sayfalık kullanıcı rehberi (`kullanici-rehberi.md`) aynı gün paylaşılır.
- Geri bildirim formu linki toplantı sohbetine bırakılır.
