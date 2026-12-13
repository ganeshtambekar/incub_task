/** Loading / error / empty placeholders that always say what to do next. */
export function Loading({ label = 'Loading…' }) {
  return (
    <div role="status" className="space-y-4" aria-label={label}>
      {[0, 1, 2].map((i) => (
        <div key={i} className="h-36 animate-pulse rounded-2xl bg-ink/5" />
      ))}
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div role="alert" className="rounded-2xl bg-danger-tint p-6 text-center">
      <p className="font-semibold text-danger">{message}</p>
      <button className="btn-ghost mt-4" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}

export function EmptyState({ title, children }) {
  return (
    <div className="rounded-2xl border-2 border-dashed border-ink/15 p-10 text-center">
      <p className="font-display text-xl font-extrabold">{title}</p>
      <div className="mt-2 text-sm text-ink-mute">{children}</div>
    </div>
  )
}
