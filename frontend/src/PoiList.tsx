import type { Poi } from './api'
import PoiLink from './PoiLink'

type Props = {
  pois: Poi[]
  onOpen: (businessId: string) => void
}

export default function PoiList({ pois, onOpen }: Props) {
  if (pois.length === 0) return <p>No results.</p>

  return (
    <ul>
      {pois.map((p) => (
        <li key={p.business_id}>
          <PoiLink businessId={p.business_id} name={p.name} onOpen={onOpen} /> ★ {p.stars} ({p.review_count} reviews)
          {p.score != null && <small> · similarity {p.score.toFixed(2)}</small>}
          <br />
          <small>
            {p.address} · {p.categories_list.slice(0, 3).join(', ')}
          </small>
        </li>
      ))}
    </ul>
  )
}
