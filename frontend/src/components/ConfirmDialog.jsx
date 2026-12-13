import { useState } from 'react'
import Modal from './Modal'

/** Asks before a destructive action and reports failures inline. */
export default function ConfirmDialog({ title, message, confirmLabel, onConfirm, onClose }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run() {
    setBusy(true)
    setError('')
    try {
      await onConfirm()
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <Modal title={title} onClose={onClose}>
      <p className="text-sm text-ink-mute">{message}</p>
      {error && (
        <p role="alert" className="mt-4 rounded-lg bg-danger-tint px-3 py-2 text-sm font-medium text-danger">
          {error}
        </p>
      )}
      <div className="mt-6 flex justify-end gap-3">
        <button type="button" className="btn-ghost" onClick={onClose} disabled={busy}>
          Keep it
        </button>
        <button type="button" className="btn-danger" onClick={run} disabled={busy}>
          {busy ? 'Working…' : confirmLabel}
        </button>
      </div>
    </Modal>
  )
}
