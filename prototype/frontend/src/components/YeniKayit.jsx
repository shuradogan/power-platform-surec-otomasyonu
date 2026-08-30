import { useEffect, useState } from 'react'
import { api, formDataOlustur, kuyrugaEkle } from '../api.js'

const TURLER = ['Arıza', 'Planlı Bakım', 'Kestirimci Bakım', 'Kontrol']
const AZAMI_KENAR = 1600 // fotoğraf istemcide küçültülür (mobil veri tasarrufu)

function fotografKucult(dosya) {
  return new Promise((coz, reddet) => {
    const img = new Image()
    img.onload = () => {
      const oran = Math.min(1, AZAMI_KENAR / Math.max(img.width, img.height))
      const c = document.createElement('canvas')
      c.width = Math.round(img.width * oran)
      c.height = Math.round(img.height * oran)
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height)
      URL.revokeObjectURL(img.src)
      coz(c.toDataURL('image/jpeg', 0.82))
    }
    img.onerror = reddet
    img.src = URL.createObjectURL(dosya)
  })
}

export default function YeniKayit({ cevrimici, bildir, tamam }) {
  const [ekipmanlar, setEkipmanlar] = useState([])
  const [form, setForm] = useState({ ekipman_kodu: '', tur: 'Arıza', aciklama: '' })
  const [foto, setFoto] = useState(null)
  const [konum, setKonum] = useState(null)
  const [gonderiliyor, setGonderiliyor] = useState(false)

  useEffect(() => {
    api.ekipmanlar().then(setEkipmanlar).catch(() => bildir('Ekipman listesi alınamadı', 'uyari'))
    navigator.geolocation?.getCurrentPosition(
      (p) => setKonum({ enlem: p.coords.latitude, boylam: p.coords.longitude }),
      () => setKonum(null),
      { enableHighAccuracy: true, timeout: 8000 },
    )
  }, [bildir])

  const gecerli = form.ekipman_kodu && form.aciklama.trim().length >= 5
  const degistir = (alan) => (e) => setForm((f) => ({ ...f, [alan]: e.target.value }))

  const fotoSec = async (e) => {
    const dosya = e.target.files?.[0]
    if (!dosya) return
    try {
      setFoto(await fotografKucult(dosya))
    } catch {
      bildir('Fotoğraf okunamadı', 'uyari')
    }
  }

  const kaydet = async (e) => {
    e.preventDefault()
    if (!gecerli) return
    const kayit = { ...form, aciklama: form.aciklama.trim(), ...konum, fotografDataUrl: foto }
    setGonderiliyor(true)
    try {
      if (cevrimici) {
        const k = await api.kayitOlustur(formDataOlustur(kayit))
        bildir(`Kayıt oluşturuldu: ${k.kayit_no}`, 'basari')
      } else if (kuyrugaEkle(kayit)) {
        bildir('Bağlantı yok – kayıt cihaza kaydedildi', 'bilgi')
      } else {
        throw new Error('Cihaz depolaması dolu')
      }
      tamam()
    } catch (err) {
      bildir(`Kaydedilemedi: ${err.message}`, 'uyari')
    } finally {
      setGonderiliyor(false)
    }
  }

  return (
    <form className="form" onSubmit={kaydet}>
      <label>Ekipman *
        <select value={form.ekipman_kodu} onChange={degistir('ekipman_kodu')} required>
          <option value="">Seçin…</option>
          {ekipmanlar.map((e) => <option key={e.kod} value={e.kod}>{e.kod} – {e.ad}</option>)}
        </select>
      </label>

      <label>Kayıt türü *
        <select value={form.tur} onChange={degistir('tur')}>
          {TURLER.map((t) => <option key={t}>{t}</option>)}
        </select>
      </label>

      <label>Açıklama *
        <textarea rows={5} maxLength={4000} value={form.aciklama} onChange={degistir('aciklama')}
          placeholder="Ne gözlemlendi? Ses, titreşim, sızıntı, alarm kodu…" />
      </label>

      <label className="foto-alan">
        {foto ? <img src={foto} alt="Önizleme" /> : <span>📷 Fotoğraf çek / ekle</span>}
        <input type="file" accept="image/*" capture="environment" onChange={fotoSec} hidden />
      </label>

      <small className="konum">
        {konum ? `Konum: ${konum.enlem.toFixed(4)}, ${konum.boylam.toFixed(4)}` : 'Konum alınamadı (kayıt yine de oluşturulur)'}
      </small>

      <button type="submit" className="birincil" disabled={!gecerli || gonderiliyor}>
        {gonderiliyor ? 'Gönderiliyor…' : cevrimici ? 'Kaydet' : 'Cihaza kaydet (çevrimdışı)'}
      </button>
    </form>
  )
}
