import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import { useAuth } from '../context/AuthContext'

export default function Register() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ full_name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/events" replace />

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await register(form)
      navigate('/events', { replace: true })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="It takes a few seconds, then you can book straight away."
      footer={
        <>
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-stage hover:underline">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={submit} className="space-y-4">
        <div>
          <label htmlFor="full_name" className="label">
            Full name
          </label>
          <input id="full_name" required maxLength={120} autoComplete="name" className="field" value={form.full_name} onChange={update('full_name')} />
        </div>
        <div>
          <label htmlFor="email" className="label">
            Email
          </label>
          <input id="email" type="email" required autoComplete="email" className="field" value={form.email} onChange={update('email')} />
        </div>
        <div>
          <label htmlFor="password" className="label">
            Password
          </label>
          <input id="password" type="password" required minLength={8} maxLength={72} autoComplete="new-password" className="field" value={form.password} onChange={update('password')} />
          <p className="mt-1.5 text-xs text-ink-mute">At least 8 characters.</p>
        </div>
        {error && (
          <p role="alert" className="rounded-lg bg-danger-tint px-3 py-2 text-sm font-medium text-danger">
            {error}
          </p>
        )}
        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? 'Creating account…' : 'Create account'}
        </button>
      </form>
    </AuthLayout>
  )
}
