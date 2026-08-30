# Bakım & Arıza Kaydı – Kod Versiyonu (React + FastAPI)

Power Apps canvas uygulamasının (`power-apps/bakim-ariza-app`) **aynı kapsamla** kodla yazılmış
karşılaştırma prototipi. AI kodlama asistanı ile bir günde çıkarıldı; amaç üretime almak değil,
low-code ile kod arasındaki farkları somut olarak görmek. Sonuçlar: [`KARSILASTIRMA.md`](KARSILASTIRMA.md).

## Kapsam (Power App ile birebir)

- Ekipman seçimi, kayıt türü, açıklama, **fotoğraf** (mobilde doğrudan kamera), konum
- Kayıt listesi: durum filtresi, kayıt no / ekipman araması
- Detay: durum güncelleme, kapatırken bitiş zamanı → duruş süresi
- **Çevrimdışı kuyruk** (localStorage), bağlantı gelince tek tuşla gönderim
- MTBF / MTTR / kullanılabilirlik (Power BI ölçüleriyle aynı tanım)

## Çalıştırma

```bash
# Backend
cd prototype/backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000/docs
pytest

# Frontend (ayrı terminal)
cd prototype/frontend
npm install
npm run dev                            # http://localhost:5173  (/api → 8000 proxy)
```

## API

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/ekipmanlar` | Ekipman listesi (ilk açılışta örnek ekipmanlar eklenir) |
| GET | `/api/kayitlar?durum=&ara=` | Kayıt listesi |
| POST | `/api/kayitlar` | `multipart/form-data`: ekipman_kodu, tur, aciklama, enlem, boylam, baslangic, fotograf |
| GET | `/api/kayitlar/{id}` | Kayıt detayı |
| PATCH | `/api/kayitlar/{id}` | `{"durum": "Kapandı"}` – kapatınca bitiş zamanı yazılır |
| GET | `/api/kayitlar/{id}/fotograf` | Fotoğraf |
| GET | `/api/metrikler?gun=30` | Ekipman bazında MTBF / MTTR / kullanılabilirlik |

## Bilinçli olarak eksik bırakılanlar

Prototip olduğu için kimlik doğrulama (Entra ID), rol bazlı yetki, denetim kaydı, Teams bildirimi
ve yedekleme yok. Bunlar Power Platform tarafında hazır geliyor; karşılaştırmanın ana bulgularından biri bu.
