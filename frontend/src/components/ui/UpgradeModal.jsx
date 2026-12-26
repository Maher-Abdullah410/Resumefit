import { Crown, X } from 'lucide-react'
import { Link } from 'react-router-dom'

export function UpgradeModal({ open, message, onClose }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm">
      <div className="rf-card w-full max-w-md p-6">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="grid size-10 place-items-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
              <Crown className="size-5" />
            </span>
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">Upgrade to ResumeFit Pro</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Test mode · No real money charged</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="size-5" />
          </button>
        </div>

        <p className="mt-4 text-sm leading-6 text-slate-600 dark:text-slate-300">
          {message || 'You have reached a Free plan limit. Upgrade to Pro for unlimited ATS analyses, Designed PDFs, photo support, and cover letter drafts.'}
        </p>

        <div className="mt-6 flex flex-wrap justify-end gap-3">
          <button type="button" onClick={onClose} className="rf-btn-secondary">
            Maybe later
          </button>
          <Link to="/pricing" onClick={onClose} className="rf-btn-primary">
            View Pro Plans
          </Link>
        </div>
      </div>
    </div>
  )
}
