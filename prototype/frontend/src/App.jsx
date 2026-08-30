import { useCallback, useEffect, useState } from 'react'
import { kuyrukOku, kuyruguGonder } from './api.js'
import KayitListesi from './components/KayitListesi.jsx'
import YeniKayit from './components/YeniKayit.jsx'
import KayitDetay from './components/KayitDetay.jsx'
import Metrikler from './components/Metrikler.jsx'

const SEKMELER = [
  { id: 'liste', ad: 'Kayıtlar' },
  { id: 'yeni', ad: '+ Yeni' },
  { id: 'metrik', ad: 'MTBF / MTTR' },
]

function useCevrimici() {
  const [cevrimici, setCevrimici] = useState(navigator.onLine)
  useEffect(() => {
    const ac = () => setCevrimici(true)
    const kapa = () => setCevrimici(false)
    window.addEventListener('online', ac)
    window.addEventListener('offline', kapa)
    return () => {
      window.removeEventListener('online', ac)
      window.removeEventListener('offline', kapa)
    }
  }, [])
  return cevrimici
}

export default function App() {
  const [sekme, setSekme] = useState('liste')
  const [seciliId, setSeciliId] = useState(null)
  const [yenile, setYenile] = useState(0)
  const [bekleyen, setBekleyen] = useState(kuyrukOku().length)
  const [bildirim, setBildirim] = useState(null)
  const cevrimici = useCevrimici()

  const bildir = useCallback((metin, tur = 'bilgi') => {
    setBildirim({ metin, tur })
    setTimeout(() => setBildirim(null), 3500)
  }, [])

  const senkronize = async () => {
    const { gonderilen, kalan } = await kuyruguGonder()
    setBekleyen(kalan)
    setYenile((x) => x + 1)
    bildir(kalan ? `${gonderilen} gönderildi, ${kalan} kaldı` : `${gonderilen} kayıt gönderildi`, kalan ? 'uyari' : 'basari')
  }

  return (
    <div className="uygulama">
      <header className="ust-bar">
        <h1>Bakım Kayıtları</h1>
        {bekleyen > 0 && (
          <button className="rozet" disabled={!cevrimici} onClick={senkronize}>
            ⟳ {bekleyen} bekleyen
          </button>
        )}
      </header>
      {!cevrimici && <div className="cevrimdisi">Çevrimdışı – yeni kayıtlar cihazda saklanır</div>}

      <nav className="sekmeler">
        {SEKMELER.map((s) => (
          <button key={s.id} className={sekme === s.id ? 'aktif' : ''} onClick={() => { setSekme(s.id); setSeciliId(null) }}>
            {s.ad}
          </button>
        ))}
      </nav>

      <main>
        {seciliId ? (
          <KayitDetay id={seciliId} geri={() => { setSeciliId(null); setYenile((x) => x + 1) }} bildir={bildir} />
        ) : sekme === 'liste' ? (
          <KayitListesi yenile={yenile} sec={setSeciliId} />
        ) : sekme === 'yeni' ? (
          <YeniKayit
            cevrimici={cevrimici}
            bildir={bildir}
            tamam={() => { setBekleyen(kuyrukOku().length); setYenile((x) => x + 1); setSekme('liste') }}
          />
        ) : (
          <Metrikler />
        )}
      </main>

      {bildirim && <div className={`bildirim ${bildirim.tur}`}>{bildirim.metin}</div>}
    </div>
  )
}
