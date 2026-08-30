import { useEffect, useState } from 'react'
import { api } from '../api.js'

const sayi = (v, ek = '') => (v == null ? '–' : `${v.toLocaleString('tr-TR')}${ek}`)

export default function Metrikler() {
  const [gun, setGun] = useState(30)
  const [satirlar, setSatirlar] = useState([])
  const [hata, setHata] = useState(null)

  useEffect(() => {
    api.metrikler(gun).then((v) => { setSatirlar(v); setHata(null) }).catch((e) => setHata(e.message))
  }, [gun])

  return (
    <section>
      <div className="filtreler">
        <label>Pencere
          <select value={gun} onChange={(e) => setGun(Number(e.target.value))}>
            {[7, 30, 90].map((g) => <option key={g} value={g}>Son {g} gün</option>)}
          </select>
        </label>
      </div>
      {hata && <p className="hata">{hata}</p>}
      <table className="metrik">
        <thead>
          <tr><th>Ekipman</th><th>Arıza</th><th>MTBF</th><th>MTTR</th><th>Kullanılabilirlik</th></tr>
        </thead>
        <tbody>
          {satirlar.map((m) => (
            <tr key={m.ekipman_kodu}>
              <td title={m.ekipman_ad}>{m.ekipman_kodu}</td>
              <td>{m.ariza}</td>
              <td>{sayi(m.mtbf_saat, ' sa')}</td>
              <td>{sayi(m.mttr_saat, ' sa')}</td>
              <td>{m.kullanilabilirlik == null ? '–' : `%${(m.kullanilabilirlik * 100).toFixed(1)}`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="not">MTBF = (planlı çalışma − duruş) / arıza · MTTR = arızi duruş / arıza. Yalnız kapanmış kayıtlar.</p>
    </section>
  )
}
