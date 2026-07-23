# Power Automate Akışları

Akış tanımları, çözüm dışa aktarımındaki `Workflows/*.json` formatındadır
(`pac solution unpack` çıktısı). Bağlantılar **connection reference** ile soyutlanmıştır;
ortam taşınırken yalnızca referanslar eşlenir.

| Akış | Tetikleyici | Ne yapar |
|---|---|---|
| `talep-kayit-onay.json` | Dataverse: `ppa_talep` eklendi | Talep edenin yöneticisini bulur, onaya gönderir, sonucu kaydeder, Teams'te bildirir |
| `bakim-ariza-bildirim.json` | Dataverse: `ppa_bakimkaydi` eklendi (tür = Arıza) | Kritik ekipmanda arıza açılınca bakım kanalına kart gönderir |
| `birim-bul.json` | Copilot Studio (Run a flow from Copilot) | Soruyu birim eşleme listesinde arar, birim ve iletişim bilgisini döner |
| `asistan-log-yaz.json` | Copilot Studio | Asistan etkileşimini `ppa_asistanlog` tablosuna yazar |
| `son-tarih-hatirlatma.json` | Hafta içi her gün 08:30 (İstanbul) | Son tarihi 2 gün içinde olan görevler için sorumluya, gecikenler için ek olarak ekip liderine Teams mesajı |
| `kullanim-metrikleri.json` | Her pazartesi 09:00 | Önceki haftanın talep, onay süresi, asistan ve bakım kaydı metriklerini hesaplar; SharePoint listesine yazar ve Teams'e özet atar |

## Kullanım metrikleri

`kullanim-metrikleri.json` her hafta şu değerleri `KullanimMetrikleri` SharePoint listesine yazar
(Power BI benimseme sayfası bu listeyi okur):

| Metrik | Hesaplama |
|---|---|
| Açılan talep | `ppa_talep` – hafta içinde oluşturulan kayıt sayısı |
| Ort. onay süresi (saat) | Onaylanan/reddedilen taleplerde `modifiedon - createdon` ortalaması |
| Asistan soru sayısı | `ppa_asistanlog` kayıt sayısı |
| Kapsam dışı oranı | `ppa_kapsamdisi = true` / toplam |
| Faydalı oranı | `ppa_geribildirim = Faydalı` / geri bildirim verilenler |
| Saha bakım kaydı | `ppa_bakimkaydi` – kaynak = Power App |
| Aktif kullanıcı | Hafta içinde en az bir kayıt oluşturan farklı kullanıcı sayısı |

Zaman kazancı tahmini Python tarafında (`python/src/ppa_tools/usage_metrics.py`) bu liste ve
başlangıç ölçümü (baseline) ile hesaplanır.

## Bağlantı referansları

| Mantıksal ad | Bağlayıcı |
|---|---|
| `ppa_DataverseBaglanti` | Microsoft Dataverse |
| `ppa_TeamsBaglanti` | Microsoft Teams |
| `ppa_OnayBaglanti` | Approvals |
| `ppa_O365KullaniciBaglanti` | Office 365 Users |
| `ppa_SharePointBaglanti` | SharePoint |

## Ortam değişkenleri

| Ad | Örnek |
|---|---|
| `ppa_BakimTeamId` | Bakım ekibinin Teams `groupId` değeri |
| `ppa_BakimKanalId` | `19:xxxx@thread.tacv2` |
| `ppa_SharePointSite` | `https://contoso.sharepoint.com/sites/Operasyon` |
| `ppa_YedekOnaylayici` | Yöneticisi bulunamayan talepler için onaylayıcı e-postası |

## Seçenek değerleri (choice)

Yayımcı ön eki `61200` olduğu için seçenek değerleri `612000000`'dan başlar.

| Tablo.sütun | Değerler |
|---|---|
| `ppa_talep.ppa_durum` | 0 Yeni, 1 Onay Bekliyor, 2 Onaylandı, 3 Reddedildi, 4 Tamamlandı |
| `ppa_bakimkaydi.ppa_tur` | 0 Arıza, 1 Planlı Bakım, 2 Kestirimci Bakım, 3 Kontrol |
| `ppa_ekipman.ppa_kritiklik` | 0 Düşük, 1 Orta, 2 Yüksek, 3 Kritik |
| `ppa_gorev.ppa_durum` | 0 Yapılacak, 1 Devam Ediyor, 2 Engellendi, 3 Tamamlandı |
