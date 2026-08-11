# Power BI – Bakım Güvenilirlik Panosu (MTBF · MTTR · Duruş)

Saha bakım kayıtları (Power App → Dataverse) ve Maden Güvenlik IoT sensör verisi (OT kaynağı)
tek bir **star schema** üzerinde birleştirilir.

## Veri modeli

```mermaid
erDiagram
    DimTarih ||--o{ FactBakimOlayi : TarihKey
    DimTarih ||--o{ FactIoTDurus : TarihKey
    DimTarih ||--o{ FactPlanliCalisma : TarihKey
    DimTarih ||--o{ FactSensorSaatlik : TarihKey
    DimEkipman ||--o{ FactBakimOlayi : EkipmanKey
    DimEkipman ||--o{ FactIoTDurus : EkipmanKey
    DimEkipman ||--o{ FactPlanliCalisma : EkipmanKey
    DimEkipman ||--o{ FactSensorSaatlik : EkipmanKey
    DimOlayTuru ||--o{ FactBakimOlayi : OlayTuruKey
    DimVardiya ||--o{ FactBakimOlayi : VardiyaKey
    DimVardiya ||--o{ FactIoTDurus : VardiyaKey

    FactBakimOlayi {
        string KayitNo
        int EkipmanKey
        int OlayTuruKey
        int TarihKey
        int VardiyaKey
        decimal DurusDk
        bool Acik
    }
    FactPlanliCalisma {
        int EkipmanKey
        int TarihKey
        decimal PlanliSaat
    }
    FactIoTDurus {
        int EkipmanKey
        int TarihKey
        decimal SureDk
    }
    FactSensorSaatlik {
        int EkipmanKey
        int TarihKey
        int Saat
        string Metrik
        decimal Ortalama
        int AlarmAdet
    }
```

**Model kuralları**

- Tüm ilişkiler tek yönlü (boyut → olgu), `1:*`.
- `DimTarih` *Mark as date table* ile işaretlenir; zaman zekâsı ölçüleri bu tabloya dayanır.
- Olgu tablolarının anahtar sütunları raporda gizlenir; kullanıcı yalnız ölçüleri ve boyut alanlarını görür.
- `FactPlanliCalisma`, MTBF paydasını (çalışma süresi) ekipman ve gün bazında verir; böylece
  filtre bağlamı ne olursa olsun MTBF doğru hesaplanır.

## Ölçüler

Tüm ölçüler `olculer.dax` dosyasındadır. Temel tanımlar:

| Ölçü | Tanım |
|---|---|
| MTBF (saat) | (Planlı çalışma − toplam duruş) / arıza sayısı |
| MTTR (saat) | Arızi duruş / arıza sayısı |
| Kullanılabilirlik % | Fiili çalışma / planlı çalışma |
| Kayıtsız Duruş (saat) | IoT'nin gördüğü ama sahadan kaydı girilmemiş duruş |

Python tarafında `ppa_tools.star_schema.guvenilirlik_metrikleri()` aynı formülleri uygular;
rapordaki değerler bununla çapraz kontrol edilir.

## Rapor sayfaları

1. **Özet** – KPI kartları (MTBF, MTTR, kullanılabilirlik, açık arıza), aylık MTBF/MTTR çizgi grafiği
2. **Ekipman** – Ekipman bazında duruş Pareto'su, kritiklik dilimleyici, matris (ekipman × ay)
3. **Duruş Analizi** – Vardiya × gün ısı haritası, olay türü dağılımı, en uzun 10 duruş
4. **OT / Sensör** – Saatlik titreşim ve sıcaklık trendi, alarm sayısı, IoT vs. kayıt karşılaştırması
5. **Benimseme** – Haftalık kullanım metrikleri (SharePoint `KullanimMetrikleri` listesi)

## Veri yenileme

| Kaynak | Bağlantı | Yenileme |
|---|---|---|
| Dataverse (`ppa_bakimkaydi`, `ppa_ekipman`) | Dataverse bağlayıcısı | Günde 8 kez |
| OT özetleri | Python çıktısı → SharePoint klasörü (`power-query/kaynaklar.pq`) | Saatlik iş + günlük yenileme |
| Kullanım metrikleri | SharePoint listesi | Haftalık |

Yerel denemede `python -m ppa_tools star-schema` çıktısındaki CSV'ler `CsvKlasoru` parametresiyle bağlanabilir.
