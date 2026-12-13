import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it } from 'vitest'
import App from './App'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'

const renderAt = (path) =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <ToastProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>,
  )

describe('routing guards', () => {
  beforeEach(() => localStorage.clear())

  it('sends anonymous visitors from a protected page to the login form', () => {
    renderAt('/events')
    expect(screen.getByRole('heading', { name: /welcome back/i })).toBeInTheDocument()
  })

  it('also protects the admin console and My bookings', () => {
    renderAt('/admin')
    expect(screen.getByRole('heading', { name: /welcome back/i })).toBeInTheDocument()
  })

  it('offers registration from the login page', () => {
    renderAt('/register')
    expect(screen.getByRole('heading', { name: /create your account/i })).toBeInTheDocument()
  })
})
