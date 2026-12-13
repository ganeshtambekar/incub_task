import { Drama, Music, Presentation, Sparkles, Trophy } from 'lucide-react'

const CATEGORIES = {
  concert: { label: 'Concert', Icon: Music, style: 'bg-stage-tint text-stage-dark' },
  conference: { label: 'Conference', Icon: Presentation, style: 'bg-sky-100 text-sky-800' },
  sports: { label: 'Sports', Icon: Trophy, style: 'bg-ok-tint text-ok' },
  theatre: { label: 'Theatre', Icon: Drama, style: 'bg-rose-100 text-rose-800' },
  other: { label: 'Other', Icon: Sparkles, style: 'bg-spot-tint text-amber-800' },
}

export const CATEGORY_OPTIONS = Object.entries(CATEGORIES).map(([value, { label }]) => ({ value, label }))

export default function CategoryBadge({ category }) {
  const { label, Icon, style } = CATEGORIES[category] ?? CATEGORIES.other
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-bold ${style}`}>
      <Icon size={13} aria-hidden="true" /> {label}
    </span>
  )
}
