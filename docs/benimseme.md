# Benimseme Süreci

Araçları kurmak işin yarısı; ekibin gerçekten kullanması için yürütülen süreç aşağıdadır.

## Aşamalar

| Hafta | Aşama | Yapılanlar |
|---|---|---|
| 0 | Başlangıç ölçümü | Ekipte kısa anket + 1 hafta gözlem: talep, prosedür arama, arıza kaydı ve toplantı aksiyonu dağıtma işleri kaç dakika sürüyor? (`python/config/zaman_olcumu.json`) |
| 1 | Pilot | 2–3 gönüllü ile sandbox'ta deneme; en çok takılınan 5 nokta düzeltildi |
| 2 | Demo + eğitim | 5 dakikalık demo (`demo-5dk.md`), ardından 30 dk uygulamalı oturum; rehber paylaşıldı |
| 3–4 | Yaygınlaştırma | Ekip liderleri yeni kayıtları yalnız uygulamadan kabul etti; eski Excel salt okunur yapıldı |
| 5+ | İzleme | Haftalık metrik akışı + aylık geri bildirim; benimseme ve zaman kazancı raporu |

## Eğitim

- **Saha (15 dk, vardiya başında):** Telefonda kayıt girme, QR, fotoğraf, çevrimdışı kayıt, kapatma.
- **Ofis ekipleri (30 dk):** Asistan, talep/onay, görev hatırlatmaları, toplantı aksiyonları.
- **Ekip liderleri (20 dk):** Onay kartları, Power BI benimseme sayfası, eskalasyonlar.
- Her oturum sonunda katılımcı kendi telefonunda bir deneme kaydı girer; "kurdum ama denemedim" kalmaz.

## Geri bildirim

Microsoft Forms, aylık, 2 dakika:

1. Son ay hangi araçları kullandınız? (çoklu seçim)
2. Her biri işinizi ne kadar kolaylaştırdı? (1–5)
3. Haftada yaklaşık ne kadar zaman kazandırıyor? (0 / <30 dk / 30–60 dk / 1–2 sa / 2+ sa)
4. En çok neyi değiştirmek isterdiniz? (serbest metin)

Ek kaynaklar: asistan cevaplarındaki 👍/👎, kapsam dışı soru listesi (eksik doküman sinyali),
destek kanalındaki sorular.

## Haftalık zaman kazancı – hesap yöntemi

Tahmin yerine **kullanım kaydı × işlem başına ölçülen fark**:

```
haftalık kazanç (dk) =
      talep sayısı              × (eski − yeni talep süresi)
    + faydalı asistan cevabı    × (eski − yeni prosedür arama süresi)
    + sahadan bakım kaydı       × (eski − yeni kayıt süresi)
    + analiz edilen toplantı    × (eski − yeni aksiyon dağıtma süresi)

faydalı asistan cevabı = soru × (1 − kapsam dışı oranı) × faydalı oranı
```

- Kullanım sayıları `kullanim-metrikleri` akışından gelir (Dataverse kayıtları, tahmin değil).
- İşlem başına süreler başlangıç ölçümünden gelir; 3 ayda bir küçük örneklemle yeniden ölçülür.
- 👎 alan ve kapsam dışı asistan soruları kazanca **sayılmaz**.
- Rapor: `python -m ppa_tools benimseme --metrikler KullanimMetrikleri.csv`

## Benimseme göstergeleri

| Gösterge | Tanım |
|---|---|
| Benimseme oranı | Haftalık aktif kullanıcı / ekip büyüklüğü |
| Saha kayıt oranı | Uygulamadan girilen arıza / IoT'nin tespit ettiği duruş (Power BI `Kayıt Kapsama %`) |
| Asistan faydalı oranı | 👍 / (👍 + 👎) |
| Ort. onay süresi | Talep oluşturma → sonuç (saat) |
| Kişi başı haftalık kazanç | Haftalık kazanç / ekip büyüklüğü |

## Sonuç tablosu

Ekip büyüklüğü ve ölçülen değerler doldurulduktan sonra `benimseme` komutunun ürettiği rapor
buraya eklenir.

| Gösterge | Başlangıç | Son 4 hafta |
|---|---|---|
| Ekip büyüklüğü | X | X |
| Benimseme oranı | – | |
| Haftalık zaman kazancı (saat) | – | |
| Asistan faydalı oranı | – | |
| Ort. onay süresi (saat) | | |
