import { Ticket } from 'lucide-react'

/** Two-panel shell shared by the login and registration pages. */
export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1.1fr_1fr]">
      <aside className="relative hidden flex-col justify-between overflow-hidden bg-ink p-12 text-white lg:flex">
        <div className="flex items-center gap-2 font-display text-2xl font-extrabold">
          <Ticket className="text-spot" size={26} aria-hidden="true" /> Boxoffice
        </div>
        <div>
          <p className="font-display text-5xl font-extrabold leading-[1.05]">
            A night worth
            <br />
            leaving the house for.
          </p>
          <p className="mt-5 max-w-sm text-white/70">Browse what is on, pick your seats and keep every ticket in one place.</p>
        </div>
        {/* Decorative ticket */}
        <div aria-hidden="true" className="relative -mb-4 ml-auto w-full max-w-sm rotate-[-4deg] rounded-2xl bg-white text-ink shadow-2xl">
          <div className="flex">
            <div className="flex-1 p-5">
              <p className="text-xs font-bold text-stage">Concert</p>
              <p className="mt-1 font-display text-xl font-extrabold">Aurora Live</p>
              <p className="text-sm text-ink-mute">Skyline Arena</p>
            </div>
            <div className="relative w-28 border-l-2 border-dashed border-ink/20 bg-stage-tint p-4 text-center">
              <span className="absolute -left-[11px] -top-[10px] h-5 w-5 rounded-full bg-ink" />
              <span className="absolute -bottom-[10px] -left-[11px] h-5 w-5 rounded-full bg-ink" />
              <p className="text-xs font-semibold">Sat</p>
              <p className="font-display text-4xl font-extrabold leading-none">18</p>
              <p className="text-xs font-semibold">Dec</p>
            </div>
          </div>
        </div>
      </aside>

      <main className="flex items-center justify-center px-5 py-12">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2 font-display text-xl font-extrabold lg:hidden">
            <Ticket className="text-stage" size={22} aria-hidden="true" /> Boxoffice
          </div>
          <h1 className="text-3xl font-extrabold">{title}</h1>
          <p className="mt-2 text-ink-mute">{subtitle}</p>
          <div className="mt-8">{children}</div>
          <p className="mt-6 text-sm text-ink-mute">{footer}</p>
        </div>
      </main>
    </div>
  )
}
