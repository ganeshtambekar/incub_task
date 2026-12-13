/** Thin fetch wrapper around the FastAPI backend. */

const BASE = import.meta.env.VITE_API_URL || ''

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

let token = null
let onUnauthorized = () => {}

export const setToken = (value) => {
  token = value
}
/** Register a callback fired when an authenticated request is rejected with 401. */
export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler
}

function toQuery(params = {}) {
  const query = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== '' && value !== null && value !== undefined && value !== false) query.set(key, value)
  })
  const text = query.toString()
  return text ? `?${text}` : ''
}

async function request(path, { method = 'GET', body, params, auth = true } = {}) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (auth && token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${BASE}${path}${toQuery(params)}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError('Cannot reach the server. Check your connection and try again.', 0)
  }

  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && auth && token) onUnauthorized()
    throw new ApiError(data?.detail || `Request failed (${response.status})`, response.status)
  }
  return data
}

export const api = {
  register: (payload) => request('/api/auth/register', { method: 'POST', body: payload, auth: false }),
  login: (email, password) => request('/api/auth/login', { method: 'POST', body: { email, password }, auth: false }),
  me: () => request('/api/auth/me'),
  logout: () => request('/api/auth/logout', { method: 'POST' }),
  logoutAll: () => request('/api/auth/logout-all', { method: 'POST' }),

  listEvents: () => request('/api/events'),
  searchEvents: (params) => request('/api/events/search', { params }),
  createEvent: (payload) => request('/api/events', { method: 'POST', body: payload }),
  updateEvent: (id, payload) => request(`/api/events/${id}`, { method: 'PUT', body: payload }),
  deleteEvent: (id) => request(`/api/events/${id}`, { method: 'DELETE' }),
  addSeats: (id, seats) => request(`/api/events/${id}/add-seats`, { method: 'POST', body: { seats } }),

  bookEvent: (id, tickets) => request(`/api/events/${id}/book`, { method: 'POST', body: { tickets } }),
  myBookings: () => request('/api/bookings/me'),
  cancelBooking: (id) => request(`/api/bookings/${id}/cancel`, { method: 'POST' }),
}
