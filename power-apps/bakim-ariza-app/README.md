# Bakım & Arıza Kaydı – Canvas App

Saha teknisyenlerinin telefondan **fotoğraflı** arıza / bakım kaydı girdiği canvas uygulaması.
Veriler Dataverse'teki `ppa_bakimkaydi` tablosuna yazılır; kritik ekipmanda arıza açıldığında
`bakim-ariza-bildirim` akışı Teams'e kart gönderir.

## Ekranlar

| Ekran | İçerik |
|---|---|
| `scrKayitlar` | Kendi / ekibimin açık kayıtları, durum filtresi, arama, çevrimdışı kuyruk göstergesi |
| `scrYeniKayit` | Ekipman seçimi (QR veya liste), tür, açıklama, fotoğraf, konum; kaydet |
| `scrDetay` | Kayıt detayı, durumu güncelleme, müdahaleyi kapatma (bitiş zamanı) |

## Öne çıkan noktalar

- **Çevrimdışı kuyruk:** Maden sahasında bağlantı kesik olabildiği için kayıt `Connection.Connected`
  false iken yerel koleksiyona (`SaveData`) yazılır, bağlantı gelince tek tuşla senkronize edilir.
- **QR ile ekipman:** Ekipman üzerindeki QR etiketinde `ppa_ekipmankodu` bulunur; tarayıcı kontrolü
  kodu okuyup açılır listeyi otomatik seçer.
- **Konum:** Kayıt anındaki `Location.Latitude/Longitude` saklanır (yalnız kayıt anında, sürekli takip yok).
- **Duruş süresi:** `ppa_durusdk` Dataverse'te hesaplanan sütundur; uygulama bitiş zamanını yazar.
- **Delegasyon:** Galeri filtreleri Dataverse'e delege edilebilir fonksiyonlarla (`Filter`, `StartsWith`,
  `=`) yazıldı; 500 kayıt sınırına takılmaz.

## Kaynak kodu

`src/` klasörü Power Apps YAML kaynak formatındadır (`*.pa.yaml`). Studio'da
*Tree view → ekran → View code* ile karşılaştırılabilir; paketleme için:

```bash
pac canvas pack --sources power-apps/bakim-ariza-app/src --msapp out/BakimAriza.msapp
```

## Veri kaynakları

- Dataverse: `Bakım Kayıtları` (`ppa_bakimkaydi`), `Ekipmanlar` (`ppa_ekipman`), `Users`
- Office 365 Users (kullanıcı adı/fotoğraf)
