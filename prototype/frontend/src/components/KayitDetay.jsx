import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { durumSinifi, tarihBicim } from './KayitListesi.jsx'

const DURUMLAR = ['Açık', 'Müdahalede', 'Parça Bekliyor', 'Kapandı']

export default function KayitDetay({ id, geri, bildir }) {
  const [k, setK] = useState(null)
  const [yeniDurum, setYeniDurum] = useState('')
  const [kaydediliyor, setKaydediliyor] = useState(false)

  useEffect(() => {
    api.kayit(id).then((v) => { setK(v); setYeniDurum(v.durum) }).catch((e) => bildir(e.message, 'uyari'))
  }, [id, bildir])

  if (!k) return <p className="bos">Yükleniyor…</p>

  const kapali = k.durum === 'Kapandı'
  const guncelle = async () => {
    setKaydediliyor(true)
    try {
      const v = await api.durumGuncelle(k.id, yeniDurum)
      setK(v)
      bildir('Kayıt güncellendi', 'basari')
    } catch (e) {
      bildir(e.message, 'uyari')
    } finally {
      setKaydediliyor(false)
    }
  }

  return (
    <section className="detay">
      <button className="baglanti" onClick={geri}>‹ Listeye dön</button>
      {k.fotograf_url && <img className="buyuk-foto" src={k.fotograf_url} alt="Arıza fotoğrafı" />}
      <h2>{k.kayit_no} <span className={`durum ${durumSinifi(k.durum)}`}>{k.durum}</span></h2>
      <dl>
        <dt>Ekipman</dt><dd>{k.ekipman_kodu} – {k.ekipman_ad}</dd>
        <dt>Tür</dt><dd>{k.tur}</dd>
        <dt>Başlangıç</dt><dd>{tarihBicim(k.baslangic)}</dd>
        {k.bitis && (<><dt>Bitiş</dt><dd>{tarihBicim(k.bitis)} ({k.durus_dk} dk)</dd></>)}
        {k.enlem != null && (<><dt>Konum</dt><dd>{k.enlem.toFixed(4)}, {k.boylam.toFixed(4)}</dd></>)}
      </dl>
      <p className="aciklama">{k.aciklama}</p>

      {!kapali && (
        <div className="guncelle">
          <select value={yeniDurum} onChange={(e) => setYeniDurum(e.target.value)}>
            {DURUMLAR.map((d) => <option key={d}>{d}</option>)}
          </select>
          <button className={yeniDurum === 'Kapandı' ? 'basari' : 'birincil'}
            disabled={yeniDurum === k.durum || kaydediliyor} onClick={guncelle}>
            {yeniDurum === 'Kapandı' ? 'Müdahaleyi kapat' : 'Durumu güncelle'}
          </button>
        </div>
      )}
    </section>
  )
}
