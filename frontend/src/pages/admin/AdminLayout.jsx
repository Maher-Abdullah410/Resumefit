import { BarChart3, CreditCard, FileSearch, LayoutDashboard, ScrollText, Users } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { PageLayout } from '../../components/SiteLayout.jsx'

const LINKS = [
  { to: '/admin', end: true, label: 'Overview', icon: LayoutDashboard },
  { to: '/admin/reviews', label: 'Resume Reviews', icon: FileSearch },
  { to: '/admin/users', label: 'Users', icon: Users },
  { to: '/admin/payments', label: 'Payments', icon: CreditCard },
  { to: '/admin/analytics', label: 'Analytics & Rules', icon: BarChart3 },
  { to: '/admin/audit-logs', label: 'Audit Log', icon: ScrollText },
]

export function AdminLayout({ title, subtitle, children }) {
  return (
    <PageLayout>
      <div className="mx-auto grid max-w-7xl gap-6 px-4 py-8 sm:px-8 lg:grid-cols-[220px_1fr]">
        <aside className="rf-card h-fit p-3">
          <p className="px-3 py-2 text-[11px] font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
            Admin Console
          </p>
          <nav className="mt-1 space-y-1">
            {LINKS.map((item) => {
              const Icon = item.icon
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${
                      isActive
                        ? 'bg-indigo-600 text-white shadow-sm'
                        : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
                    }`
                  }
                >
                  <Icon className="size-4" />
                  {item.label}
                </NavLink>
              )
            })}
          </nav>
        </aside>

        <div className="min-w-0 space-y-6">
          <div>
            <h1 className="text-2xl font-black tracking-tight text-slate-900 dark:text-white sm:text-3xl">{title}</h1>
            {subtitle && <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>}
          </div>
          {children}
        </div>
      </div>
    </PageLayout>
  )
}
