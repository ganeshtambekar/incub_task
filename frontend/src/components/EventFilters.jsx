import { Search, X } from 'lucide-react'
import { CATEGORY_OPTIONS } from './CategoryBadge'

export const EMPTY_FILTERS = { q: '', category: '', date_from: '', date_to: '', min_price: '', max_price: '' }

export const hasActiveFilters = (filters) => Object.values(filters).some((v) => v !== '')

/** Controlled search + filter bar; the parent decides when to query the API. */
export default function EventFilters({ filters, onChange }) {
  const set = (field) => (e) => onChange({ ...filters, [field]: e.target.value })

  return (
    <section aria-label="Search and filter events" className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-ink/10">
      <div className="relative">
        <Search size={18} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-mute" aria-hidden="true" />
        <input type="search" aria-label="Search events" placeholder="Search by event name, venue or code" className="field !pl-10" value={filters.q} onChange={set('q')} />
      </div>

      <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Category">
        {[{ value: '', label: 'All' }, ...CATEGORY_OPTIONS].map(({ value, label }) => (
          <button
            key={value || 'all'}
            type="button"
            aria-pressed={filters.category === value}
            onClick={() => onChange({ ...filters, category: value })}
            className={`rounded-full px-3.5 py-1.5 text-sm font-semibold transition-colors ${
              filters.category === value ? 'bg-ink text-white' : 'bg-paper text-ink hover:bg-stage-tint'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <details className="group mt-3">
        <summary className="cursor-pointer text-sm font-semibold text-stage">Date and price</summary>
        <div className="mt-3 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <div>
            <label htmlFor="date_from" className="label">From date</label>
            <input id="date_from" type="date" className="field" value={filters.date_from} onChange={set('date_from')} />
          </div>
          <div>
            <label htmlFor="date_to" className="label">To date</label>
            <input id="date_to" type="date" className="field" value={filters.date_to} onChange={set('date_to')} />
          </div>
          <div>
            <label htmlFor="min_price" className="label">Min price</label>
            <input id="min_price" type="number" min="0" step="any" className="field" value={filters.min_price} onChange={set('min_price')} />
          </div>
          <div>
            <label htmlFor="max_price" className="label">Max price</label>
            <input id="max_price" type="number" min="0" step="any" className="field" value={filters.max_price} onChange={set('max_price')} />
          </div>
        </div>
      </details>

      {hasActiveFilters(filters) && (
        <button type="button" onClick={() => onChange(EMPTY_FILTERS)} className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-ink-mute hover:text-ink">
          <X size={14} aria-hidden="true" /> Clear filters
        </button>
      )}
    </section>
  )
}
