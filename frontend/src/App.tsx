import { useEffect, useState } from 'react'
import { api, type User } from './api'

export default function App() {
  const [users, setUsers] = useState<User[]>([])
  const [userId, setUserId] = useState('')

  useEffect(() => {
    api.users().then((list) => {
      setUsers(list)
      if (list.length > 0) setUserId(list[0].user_id)
    })
  }, [])

  return (
    <div className="app">
      <header>
        <h1>Smart Tourism</h1>
        <label>
          User:{' '}
          <select value={userId} onChange={(e) => setUserId(e.target.value)}>
            {users.map((u) => (
              <option key={u.user_id} value={u.user_id}>
                {u.username} ({u.preferred_category ?? 'no preference'})
              </option>
            ))}
          </select>
        </label>
      </header>
    </div>
  )
}
