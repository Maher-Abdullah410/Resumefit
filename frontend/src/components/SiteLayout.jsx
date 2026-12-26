import { Moon, ShieldCheck, Sparkles, Sun } from 'lucide-react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useTheme } from '../context/ThemeContext.jsx'

function navClass({ isActive }) {
  return isActive
    ? 'text-indigo-600 font-semibold dark:text-indigo-400'
    : 'text-slate-600 hover:text-indigo-600 dark:text-slate-300 dark:hover:text-indigo-400'
}

export function SiteHeader() {
  const { user, logout } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const navigate = useNavigate()

  const signOut = async () => {
    await logout()
    navigate('/')
  }

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-md dark:border-slate-800 dark:bg-slate-950/90">
      <nav
        className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-8"
        aria-label="Main navigation"
      >
        <Link
          to={user ? '/dashboard' : '/'}
          className="flex items-center gap-2 text-xl font-black tracking-tight text-slate-950 dark:text-white"
        >
          <span className="grid size-8 place-items-center rounded-xl bg-gradient-to-br from-indigo-600 to-sky-500 text-white shadow-sm">
            <Sparkles className="size-4" />
          </span>
          <span>
            Resume<span className="text-indigo-600 dark:text-indigo-400">Fit</span>
          </span>
        </Link>

        <div className="hidden items-center gap-6 text-sm font-medium md:flex">
          {user ? (
            <>
              <NavLink to="/dashboard" className={navClass}>
                Dashboard
              </NavLink>
              <NavLink to="/analyze" className={navClass}>
                ATS Analyzer
              </NavLink>
              <NavLink to="/builder" className={navClass}>
                Resume Builder
              </NavLink>
              <NavLink to="/pricing" className={navClass}>
                Pricing
              </NavLink>
              <NavLink to="/billing" className={navClass}>
                Billing
              </NavLink>
              {user.role === 'admin' && (
                <NavLink
                  to="/admin"
                  className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700 hover:bg-indigo-100 dark:bg-indigo-950 dark:text-indigo-300"
                >
                  <ShieldCheck className="size-3.5" />
                  Admin
                </NavLink>
              )}
            </>
          ) : (
            <>
              <a href="/#features" className="text-slate-600 hover:text-indigo-600 dark:text-slate-300">
                Features
              </a>
              <a href="/#how-it-works" className="text-slate-600 hover:text-indigo-600 dark:text-slate-300">
                How it works
              </a>
              <NavLink to="/pricing" className={navClass}>
                Pricing
              </NavLink>
              <NavLink to="/about" className={navClass}>
                About
              </NavLink>
            </>
          )}
        </div>

        <div className="flex items-center gap-2 sm:gap-3">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="grid size-9 place-items-center rounded-xl border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            {theme === 'dark' ? <Sun className="size-4" /> : <Moon className="size-4" />}
          </button>

          {user ? (
            <>
              <Link
                to="/settings"
                className="hidden rounded-xl border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800 sm:inline-flex"
              >
                {user.full_name}
              </Link>
              <button type="button" onClick={signOut} className="rf-btn-secondary px-3 py-1.5 text-xs sm:text-sm">
                Log out
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="rf-btn-secondary px-3 py-1.5">
                Log in
              </Link>
              <Link to="/signup" className="rf-btn-primary px-4 py-1.5">
                Get started
              </Link>
            </>
          )}
        </div>
      </nav>

      <div className="flex gap-5 overflow-x-auto border-t border-slate-100 px-4 py-2 text-xs font-medium text-slate-600 dark:border-slate-800 dark:text-slate-300 md:hidden">
        {user ? (
          <>
            <Link to="/dashboard" className="shrink-0">Dashboard</Link>
            <Link to="/analyze" className="shrink-0">Analyzer</Link>
            <Link to="/builder" className="shrink-0">Builder</Link>
            <Link to="/pricing" className="shrink-0">Pricing</Link>
            <Link to="/billing" className="shrink-0">Billing</Link>
            <Link to="/settings" className="shrink-0">Settings</Link>
            {user.role === 'admin' && <Link to="/admin" className="shrink-0 font-bold text-indigo-600">Admin</Link>}
          </>
        ) : (
          <>
            <a href="/#features" className="shrink-0">Features</a>
            <Link to="/pricing" className="shrink-0">Pricing</Link>
            <Link to="/about" className="shrink-0">About</Link>
            <Link to="/contact" className="shrink-0">Contact</Link>
          </>
        )}
      </div>
    </header>
  )
}

export function SiteFooter() {
  return (
    <footer className="border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
      <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-6 text-xs text-slate-500 dark:text-slate-400 sm:flex-row sm:items-center sm:justify-between sm:px-8">
        <div>
          <p className="font-medium text-slate-600 dark:text-slate-300">
            ATS scores are estimates for resume preparation, not hiring guarantees.
          </p>
          <p className="mt-0.5">
            PTUT Software Engineering Technology Project · Payment gateways run in Test Mode (no real money charged).
          </p>
        </div>
        <div className="flex flex-wrap gap-4">
          <Link to="/pricing" className="hover:text-indigo-600 dark:hover:text-indigo-400">Pricing</Link>
          <Link to="/about" className="hover:text-indigo-600 dark:hover:text-indigo-400">About</Link>
          <Link to="/privacy" className="hover:text-indigo-600 dark:hover:text-indigo-400">Privacy</Link>
          <Link to="/terms" className="hover:text-indigo-600 dark:hover:text-indigo-400">Terms</Link>
          <Link to="/contact" className="hover:text-indigo-600 dark:hover:text-indigo-400">Contact</Link>
        </div>
      </div>
    </footer>
  )
}

export function PageLayout({ children }) {
  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 dark:bg-[#0B1120] dark:text-slate-100">
      <SiteHeader />
      <main className="flex-1">{children}</main>
      <SiteFooter />
    </div>
  )
}
