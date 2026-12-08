import { useEffect, useState } from 'react'
import { api, type User } from './api'
import Nearby from './Nearby'
import PoiDetails from './PoiDetails'
import Profile from './Profile'
import Recommendations from './Recommendations'
import Search from './Search'

const TABS = ['Search', 'Nearby', 'Profile', 'Recommendations'] as const
type Tab = (typeof TABS)[number]

export default function App() {
  const [users, setUsers] = useState<User[]>([])
  const [userId, setUserId] = useState('')
  const [tab, setTab] = useState<Tab>('Search')
  const [poiId, setPoiId] = useState<string | null>(null)

  // selectUserId: switch to this user after reloading (used after creating a new one)
  function loadUsers(selectUserId?: string) {
    api.users().then((list) => {
      setUsers(list)
      setUserId((current) => selectUserId ?? (current || list[0]?.user_id || ''))
    })
  }

  useEffect(() => loadUsers(), [])

  return (
    <main className="container">
      <nav>
        <ul>
          <li>
            <strong>Smart Tourism</strong>
          </li>
          {TABS.map((t) => (
            <li key={t}>
              <button className={t === tab ? '' : 'outline'} onClick={() => { setTab(t); setPoiId(null) }}>
                {t}
              </button>
            </li>
          ))}
        </ul>
        <ul>
          <li>
            <select value={userId} onChange={(e) => setUserId(e.target.value)} aria-label="User">
              {users.map((u) => (
                <option key={u.user_id} value={u.user_id}>
                  {u.username} ({u.preferred_category ?? 'no preference'})
                </option>
              ))}
            </select>
          </li>
        </ul>
      </nav>

      {poiId && <PoiDetails businessId={poiId} userId={userId} onBack={() => setPoiId(null)} />}

      {/* the tab stays mounted (only hidden) while details are open, so its state survives "Back" */}
      <div hidden={poiId !== null}>
        {tab === 'Search' && <Search userId={userId} onOpen={setPoiId} />}
        {tab === 'Nearby' && <Nearby userId={userId} onOpen={setPoiId} />}
        {tab === 'Profile' && <Profile userId={userId} active={poiId === null} onOpen={setPoiId} onUsersChanged={loadUsers} />}
        {tab === 'Recommendations' && <Recommendations userId={userId} active={poiId === null} onOpen={setPoiId} />}
      </div>
    </main>
  )
}
