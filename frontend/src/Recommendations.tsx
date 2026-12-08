import { useEffect, useState } from 'react'
import { api, type Recommendations as RecommendationsData } from './api'
import PoiList from './PoiList'

type Props = {
  userId: string
  active: boolean
  onOpen: (businessId: string) => void
}

const STRATEGY_TEXT: Record<string, string> = {
  favorites: 'Places similar to your favorites (average of their embeddings, searched in Qdrant).',
  preferred_category: 'You have no favorites yet, so these are based on your preferred category.',
  none: 'Add some favorites or set a preferred category in your profile to get recommendations.',
}

export default function Recommendations({ userId, active, onOpen }: Props) {
  const [data, setData] = useState<RecommendationsData | null>(null)
  const [error, setError] = useState('')

  // reload when coming back from details: viewed places are excluded, new favorites change the result
  useEffect(() => {
    if (!userId || !active) return
    api.recommendations(userId).then(setData).catch((err) => setError(err.message))
  }, [userId, active])

  if (error) return <p className="error">{error}</p>
  if (!data) return <p aria-busy="true">Loading...</p>

  return (
    <section>
      <h2>Recommended for you</h2>
      <p>
        <small>{STRATEGY_TEXT[data.strategy]}</small>
      </p>
      {data.strategy !== 'none' && <PoiList pois={data.items} onOpen={onOpen} />}
    </section>
  )
}
