import { useEffect, useState, type FormEvent } from 'react'
import { api, type Profile as ProfileData } from './api'
import PoiLink from './PoiLink'

type Props = {
  userId: string
  active: boolean
  onOpen: (businessId: string) => void
  onUsersChanged: (selectUserId?: string) => void
}

const formatTime = (ts: string) => ts.slice(0, 16).replace('T', ' ')

export default function Profile({ userId, active, onOpen, onUsersChanged }: Props) {
  const [profile, setProfile] = useState<ProfileData | null>(null)
  const [category, setCategory] = useState('')
  const [error, setError] = useState('')
  const [newUser, setNewUser] = useState({ username: '', email: '', preferred_category: '' })

  // reload also when coming back from POI details (a new view or favorite may have been added there)
  useEffect(() => {
    if (!userId || !active) return
    api
      .profile(userId)
      .then((p) => {
        setProfile(p)
        setCategory(p.preferred_category ?? '')
      })
      .catch((err) => setError(err.message))
  }, [userId, active])

  function savePreferences(e: FormEvent) {
    e.preventDefault()
    api
      .updatePreferences(userId, { preferred_category: category || null })
      .then((user) => {
        setProfile((p) => p && { ...p, ...user })
        onUsersChanged() // the user dropdown shows the preference too
      })
      .catch((err) => setError(err.message))
  }

  function removeFavorite(businessId: string) {
    api
      .removeFavorite(userId, businessId)
      .then(() => setProfile((p) => p && { ...p, favorites: p.favorites.filter((f) => f.business_id !== businessId) }))
      .catch((err) => setError(err.message))
  }

  function createUser(e: FormEvent) {
    e.preventDefault()
    api
      .createUser({ ...newUser, preferred_category: newUser.preferred_category || null })
      .then((user) => {
        setNewUser({ username: '', email: '', preferred_category: '' })
        onUsersChanged(user.user_id)
      })
      .catch((err) => setError(err.message))
  }

  if (!profile) return <p aria-busy="true">Loading...</p>

  return (
    <section>
      {error && <p className="error">{error}</p>}
      <h2>{profile.username}</h2>
      <p>
        {profile.email} · member since {formatTime(profile.created_at).slice(0, 10)}
      </p>

      <form role="group" onSubmit={savePreferences}>
        <input value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Preferred category, e.g. Museums" aria-label="Preferred category" />
        <button>Save preference</button>
      </form>

      <h3>Favorites ({profile.favorites.length})</h3>
      <table>
        <tbody>
          {profile.favorites.map((f) => (
            <tr key={f.business_id}>
              <td>
                <PoiLink businessId={f.business_id} name={f.name} onOpen={onOpen} />
              </td>
              <td>★ {f.stars}</td>
              <td>
                <small>saved {formatTime(f.saved_at)}</small>
              </td>
              <td>
                <button className="outline secondary" onClick={() => removeFavorite(f.business_id)}>
                  Remove
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Recent activity</h3>
      <table>
        <tbody>
          {profile.activity.map((a, i) => (
            <tr key={i}>
              <td>
                <small>{formatTime(a.timestamp)}</small>
              </td>
              <td>{a.action}</td>
              <td>
                <PoiLink businessId={a.business_id} name={a.name} onOpen={onOpen} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <details>
        <summary>Create a new user</summary>
        <form onSubmit={createUser}>
          <input value={newUser.username} onChange={(e) => setNewUser({ ...newUser, username: e.target.value })} placeholder="Username" required />
          <input type="email" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} placeholder="Email" required />
          <input
            value={newUser.preferred_category}
            onChange={(e) => setNewUser({ ...newUser, preferred_category: e.target.value })}
            placeholder="Preferred category (optional)"
          />
          <button>Create user</button>
        </form>
      </details>
    </section>
  )
}
