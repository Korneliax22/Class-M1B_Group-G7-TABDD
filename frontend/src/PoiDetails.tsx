import { useEffect, useState, type FormEvent } from 'react'
import { api, type PoiDetail } from './api'

type Props = {
  businessId: string
  userId: string
  onBack: () => void
}

export default function PoiDetails({ businessId, userId, onBack }: Props) {
  const [poi, setPoi] = useState<PoiDetail | null>(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [stars, setStars] = useState(5)
  const [text, setText] = useState('')

  useEffect(() => {
    api.poi(businessId, userId).then(setPoi).catch((err) => setError(err.message))
  }, [businessId, userId])

  function addFavorite() {
    api
      .addFavorite(userId, businessId)
      .then((res) => setMessage(res.added ? 'Added to favorites.' : 'Already in favorites.'))
      .catch((err) => setError(err.message))
  }

  function submitReview(e: FormEvent) {
    e.preventDefault()
    api
      .addReview(businessId, { user_id: userId, stars, text })
      .then((res) => {
        // update the page from the response instead of reloading it (a reload would log another view)
        setPoi((p) => p && { ...p, ...res.updated_poi_core, reviews: [res.review, ...p.reviews] })
        setText('')
      })
      .catch((err) => setError(err.message))
  }

  if (error) return <p className="error">{error}</p>
  if (!poi) return <p aria-busy="true">Loading...</p>

  return (
    <section>
      <button className="secondary" onClick={onBack}>
        ← Back
      </button>
      <h2>{poi.name}</h2>
      <p>
        ★ {poi.stars} ({poi.review_count} reviews) · {poi.is_open ? 'open' : 'closed'}
        <br />
        {poi.address}, {poi.city} {poi.postal_code}
        <br />
        <small>{poi.categories_list.join(', ')}</small>
      </p>
      <p>
        <button onClick={addFavorite}>Add to favorites</button> {message}
      </p>

      {Object.keys(poi.hours).length > 0 && (
        <details>
          <summary>Opening hours</summary>
          <ul>
            {Object.entries(poi.hours).map(([day, hours]) => (
              <li key={day}>
                {day}: {hours}
              </li>
            ))}
          </ul>
        </details>
      )}

      <h3>Write a review</h3>
      <form onSubmit={submitReview}>
        <select value={stars} onChange={(e) => setStars(Number(e.target.value))} aria-label="Stars">
          {[5, 4, 3, 2, 1].map((s) => (
            <option key={s} value={s}>
              {s} ★
            </option>
          ))}
        </select>
        <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Your review" required />
        <button>Submit review</button>
      </form>

      <h3>Reviews</h3>
      {poi.reviews.map((r) => (
        <article key={r.review_id}>
          <header>
            ★ {r.stars} <small>{r.date}</small>
          </header>
          {r.text}
        </article>
      ))}
    </section>
  )
}
