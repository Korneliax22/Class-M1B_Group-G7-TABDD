import { useState, type FormEvent } from 'react'
import { api, type Poi } from './api'
import PoiList from './PoiList'

type Props = {
  userId: string
  onOpen: (businessId: string) => void
}

export default function Nearby({ userId, onOpen }: Props) {
  // default point: Philadelphia City Hall
  const [lat, setLat] = useState('39.9526')
  const [lon, setLon] = useState('-75.1652')
  const [radiusKm, setRadiusKm] = useState('1')
  const [category, setCategory] = useState('')
  const [results, setResults] = useState<Poi[] | null>(null)
  const [error, setError] = useState('')

  function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    api.nearby(lat, lon, radiusKm, category).then(setResults).catch((err) => setError(err.message))
  }

  function open(businessId: string) {
    api.logActivity(userId, { business_id: businessId, action: 'map_click' })
    onOpen(businessId)
  }

  return (
    <section>
      <h2>Places nearby</h2>
      <form onSubmit={submit}>
        <div className="grid">
          <label>
            Latitude
            <input type="number" step="any" value={lat} onChange={(e) => setLat(e.target.value)} required />
          </label>
          <label>
            Longitude
            <input type="number" step="any" value={lon} onChange={(e) => setLon(e.target.value)} required />
          </label>
          <label>
            Radius (km)
            <input type="number" step="0.1" min="0.1" value={radiusKm} onChange={(e) => setRadiusKm(e.target.value)} required />
          </label>
          <label>
            Category
            <input value={category} onChange={(e) => setCategory(e.target.value)} placeholder="e.g. Museums" />
          </label>
        </div>
        <button>Find nearby</button>
      </form>
      {error && <p className="error">{error}</p>}
      {results && <PoiList pois={results} onOpen={open} />}
    </section>
  )
}
