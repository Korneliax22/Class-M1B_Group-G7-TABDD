// Types come from the FastAPI OpenAPI spec (src/schema.d.ts), regenerate with: npm run gen:api
import type { components } from './schema'

type Schemas = components['schemas']
export type User = Schemas['UserOut']
export type Poi = Schemas['PoiOut']
export type PoiDetail = Schemas['PoiDetailOut']
export type Profile = Schemas['ProfileOut']
export type Recommendations = Schemas['RecommendationsOut']
export type ActivityCreate = Schemas['ActivityCreate']

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const res = await fetch('/api' + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) {
    throw new Error(`${res.status}: ${await res.text()}`)
  }
  return res.json()
}

export const api = {
  users: () => request<User[]>('/users?limit=1000'),
  createUser: (body: Schemas['UserCreate']) => request<User>('/users', 'POST', body),
  updatePreferences: (userId: string, body: Schemas['PreferencesUpdate']) =>
    request<User>(`/users/${userId}/preferences`, 'PATCH', body),
  profile: (userId: string) => request<Profile>(`/users/${userId}/profile`),
  addFavorite: (userId: string, businessId: string) =>
    request<Record<string, boolean>>(`/users/${userId}/favorites/${businessId}`, 'POST'),
  removeFavorite: (userId: string, businessId: string) =>
    request<Record<string, boolean>>(`/users/${userId}/favorites/${businessId}`, 'DELETE'),
  logActivity: (userId: string, body: ActivityCreate) =>
    request<Schemas['ActivityOut']>(`/users/${userId}/activity`, 'POST', body),

  search: (q: string, minStars: string) =>
    request<Poi[]>('/search?' + new URLSearchParams({ q, city: 'Philadelphia', ...(minStars && { min_stars: minStars }) })),
  nearby: (lat: string, lon: string, radiusKm: string, category: string) =>
    request<Poi[]>('/geo/nearby?' + new URLSearchParams({ lat, lon, radius_km: radiusKm, ...(category && { category }) })),
  recommendations: (userId: string) => request<Recommendations>(`/recommendations/${userId}`),

  poi: (businessId: string, userId: string) => request<PoiDetail>(`/pois/${businessId}?user_id=${userId}`),
  addReview: (businessId: string, body: Schemas['ReviewCreate']) =>
    request<Schemas['ReviewCreatedOut']>(`/pois/${businessId}/reviews`, 'POST', body),
}
