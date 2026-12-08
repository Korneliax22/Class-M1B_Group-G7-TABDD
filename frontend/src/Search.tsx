import { useState, type FormEvent } from 'react'
import { api, type Poi } from './api'
import PoiList from './PoiList'

type Props = {
  userId: string
  onOpen: (businessId: string) => void
}

export default function Search({ userId, onOpen }: Props) {
  const [q, setQ] = useState('')
  const [minStars, setMinStars] = useState('')
  const [results, setResults] = useState<Poi[] | null>(null)
  const [error, setError] = useState('')

  function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    api.search(q, minStars).then(setResults).catch((err) => setError(err.message))
  }

  function open(businessId: string) {
    api.logActivity(userId, { business_id: businessId, action: 'semantic_search_hit' })
    onOpen(businessId)
  }

  return (
    <section>
      <h2>Natural language search</h2>
      {/* role="group" makes Pico put the fields in one row */}
      <form role="group" onSubmit={submit}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. quiet cafe with free wifi" required />
        <select value={minStars} onChange={(e) => setMinStars(e.target.value)} aria-label="Minimum rating">
          <option value="">any rating</option>
          <option value="3">3+ stars</option>
          <option value="4">4+ stars</option>
          <option value="4.5">4.5+ stars</option>
        </select>
        <button>Search</button>
      </form>
      {error && <p className="error">{error}</p>}
      {results && <PoiList pois={results} onOpen={open} />}
    </section>
  )
}
