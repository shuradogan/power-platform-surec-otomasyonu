// FastAPI istemcisi + çevrimdışı kuyruk (Power App'teki SaveData/LoadData karşılığı)

const KUYRUK_ANAHTARI = 'ppa_bakim_kuyruk'

async function istek(yol, secenekler = {}) {
  const r = await fetch(yol, secenekler)
  if (!r.ok) {
    let mesaj = `${r.status} ${r.statusText}`
    try {
      const govde = await r.json()
      mesaj = typeof govde.detail === 'string' ? govde.detail : JSON.stringify(govde.detail)
    } catch { /* gövde JSON değil */ }
    throw new Error(mesaj)
  }
  return r.status === 204 ? null : r.json()
}

export const api = {
  ekipmanlar: () => istek('/api/ekipmanlar'),
  kayitlar: ({ durum, ara } = {}) => {
    const p = new URLSearchParams()
    if (durum && durum !== 'Tümü') p.set('durum', durum)
    if (ara) p.set('ara', ara)
    return istek(`/api/kayitlar?${p}`)
  },
  kayit: (id) => istek(`/api/kayitlar/${id}`),
  kayitOlustur: (formData) => istek('/api/kayitlar', { method: 'POST', body: formData }),
  durumGuncelle: (id, durum) =>
    istek(`/api/kayitlar/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ durum }),
    }),
  metrikler: (gun = 30) => istek(`/api/metrikler?gun=${gun}`),
}

// --- çevrimdışı kuyruk ---------------------------------------------------
export function kuyrukOku() {
  try {
    return JSON.parse(localStorage.getItem(KUYRUK_ANAHTARI) || '[]')
  } catch {
    return []
  }
}

function kuyrukYaz(liste) {
  try {
    localStorage.setItem(KUYRUK_ANAHTARI, JSON.stringify(liste))
    return true
  } catch {
    return false // depolama dolu / kapalı
  }
}

export function kuyrugaEkle(kayit) {
  return kuyrukYaz([...kuyrukOku(), { ...kayit, baslangic: new Date().toISOString() }])
}

function dataUrlToBlob(dataUrl) {
  const [baslik, veri] = dataUrl.split(',')
  const tur = baslik.match(/data:(.*);base64/)?.[1] || 'image/jpeg'
  const ikili = atob(veri)
  const dizi = new Uint8Array(ikili.length)
  for (let i = 0; i < ikili.length; i++) dizi[i] = ikili.charCodeAt(i)
  return new Blob([dizi], { type: tur })
}

export function formDataOlustur(k) {
  const fd = new FormData()
  fd.append('ekipman_kodu', k.ekipman_kodu)
  fd.append('tur', k.tur)
  fd.append('aciklama', k.aciklama)
  if (k.enlem != null) fd.append('enlem', k.enlem)
  if (k.boylam != null) fd.append('boylam', k.boylam)
  if (k.baslangic) fd.append('baslangic', k.baslangic)
  if (k.fotografDataUrl) fd.append('fotograf', dataUrlToBlob(k.fotografDataUrl), 'foto')
  return fd
}

export async function kuyruguGonder() {
  const kalan = []
  let gonderilen = 0
  for (const k of kuyrukOku()) {
    try {
      await api.kayitOlustur(formDataOlustur(k))
      gonderilen++
    } catch {
      kalan.push(k)
    }
  }
  kuyrukYaz(kalan)
  return { gonderilen, kalan: kalan.length }
}
