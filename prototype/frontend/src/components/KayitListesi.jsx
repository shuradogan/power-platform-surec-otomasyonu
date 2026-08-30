import { useEffect, useState } from 'react'
import { api } from '../api.js'

const DURUMLAR = ['Açık', 'Müdahalede', 'Parça Bekliyor', 'Kapandı', 'Tümü']

export const durumSinifi = (d) =>
  ({ 'Açık': 'd-acik', 'Müdahalede': 'd-mudahale', 'Parça Bekliyor': 'd-parca', 'Kapandı': 'd-kapandi' })[d] || ''

export const tarihBicim = (iso) =>
  iso ? new Date(iso).toLocaleString('tr-TR', { dateStyle: 'short', timeStyle: 'short' }) : '-'

export default function KayitListesi({ yenile, sec }) {
  const [durum, setDurum] = useState('Açık')
  const [ara, setAra] = useState('')
  const [kayitlar, setKayitlar] = useState([])
  const [yukleniyor, setYukleniyor] = useState(true)
  const [hata, setHata] = useState(null)

  useEffect(() => {
    let iptal = false
    const zamanlayici = setTimeout(async () => {
      setYukleniyor(true)
      try {
        const veri = await api.kayitlar({ durum, ara: ara.trim() })
        if (!iptal) { setKayitlar(veri); setHata(null) }
      } catch (e) {
        if (!iptal) setHata(e.message)
      } finally {
        if (!iptal) setYukleniyor(false)
      }
    }, 250) // arama kutusu için gecikme
    return () => { iptal = true; clearTimeout(zamanlayici) }
  }, [durum, ara, yenile])

  return (
    <section>
      <div className="filtreler">
        <input placeholder="Kayıt no veya ekipman ara" value={ara} onChange={(e) => setAra(e.target.value)} />
        <select value={durum} onChange={(e) => setDurum(e.target.value)}>
          {DURUMLAR.map((d) => <option key={d}>{d}</option>)}
        </select>
      </div>

      {hata && <p className="hata">Kayıtlar alınamadı: {hata}</p>}
      {!hata && !yukleniyor && kayitlar.length === 0 && <p className="bos">Bu filtrede kayıt yok.</p>}

      <ul className="liste">
        {kayitlar.map((k) => (
          <li key={k.id} onClick={() => sec(k.id)}>
            {k.fotograf_url ? <img src={k.fotograf_url} alt="" loading="lazy" /> : <div className="foto-yok">📷</div>}
            <div className="icerik">
              <strong>{k.kayit_no} · {k.ekipman_kodu}</strong>
              <span>{k.ekipman_ad} – {k.tur}</span>
              <small>{tarihBicim(k.baslangic)}</small>
            </div>
            <span className={`durum ${durumSinifi(k.durum)}`}>{k.durum}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
