import { Copy, Download, FilePlus2, FileText, Pencil, Sparkles, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { UpgradeModal } from '../components/ui/UpgradeModal.jsx'
import { api, triggerBlobDownload } from '../services/api.js'

function displayDate(value) {
  return new Date(value).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
}

function scoreBadge(score) {
  if (score >= 80) return 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
  if (score >= 50) return 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300'
  return 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [analyses, setAnalyses] = useState([])
  const [resumes, setResumes] = useState([])
  const [usage, setUsage] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [upgradeMsg, setUpgradeMsg] = useState('')

  const loadAll = async () => {
    setLoading(true)
    setError('')
    try {
      const [a, r, u] = await Promise.all([
        api.listAnalyses(),
        api.listBuilderResumes(),
        api.getUsage(),
      ])
      setAnalyses(a)
      setResumes(r)
      setUsage(u)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const removeAnalysis = async (id) => {
    if (!window.confirm('Delete this saved analysis?')) return
    try {
      await api.deleteAnalysis(id)
      setAnalyses((items) => items.filter((i) => i.id !== id))
    } catch (err) {
      setError(err.message)
    }
  }

  const removeResume = async (id) => {
    if (!window.confirm('Delete this saved resume and its photo?')) return
    try {
      await api.deleteBuilderResume(id)
      setResumes((items) => items.filter((i) => i.id !== id))
    } catch (err) {
      setError(err.message)
    }
  }

  const duplicateResume = async (id) => {
    try {
      const copy = await api.duplicateBuilderResume(id)
      setResumes((items) => [copy, ...items])
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    }
  }

  const downloadPdf = async (id, mode, title) => {
    try {
      const blob = await api.downloadBuilderPdf(id, mode)
      triggerBlobDownload(blob, `${title.replace(/\s+/g, '_')}_${mode}.pdf`)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    }
  }

  const avgScore = analyses.length
    ? Math.round(analyses.reduce((acc, a) => acc + a.ats_score, 0) / analyses.length)
    : null

  return (
    <PageLayout>
      <UpgradeModal open={Boolean(upgradeMsg)} message={upgradeMsg} onClose={() => setUpgradeMsg('')} />
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
              Workspace
            </p>
            <h1 className="mt-1 text-3xl font-black tracking-tight text-slate-900 dark:text-white">Dashboard</h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Manage your ATS analyses, built resumes, and monthly plan usage.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link to="/builder" className="rf-btn-secondary">
              <FilePlus2 className="size-4" />
              Build from scratch
            </Link>
            <Link to="/analyze" className="rf-btn-primary">
              <Sparkles className="size-4" />
              New ATS analysis
            </Link>
          </div>
        </div>

        {error && (
          <p role="alert" className="mt-6 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
            {error}
          </p>
        )}

        <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <article className="rf-card p-5">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Current Plan</p>
            <div className="mt-1.5 flex items-center justify-between">
              <p className="text-xl font-black text-slate-900 dark:text-white">{usage?.plan_name || 'Free Starter'}</p>
              {usage?.plan_code === 'free' && (
                <Link to="/pricing" className="text-xs font-bold text-indigo-600 hover:underline dark:text-indigo-400">
                  Upgrade
                </Link>
              )}
            </div>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
              Analyses: {usage ? `${usage.analyses_used} / ${usage.analyses_limit === -1 ? '∞' : usage.analyses_limit}` : '—'}
            </p>
          </article>

          <article className="rf-card p-5">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">AI Rewrites ({usage?.period_ym || 'Month'})</p>
            <p className="mt-1.5 text-2xl font-black text-slate-900 dark:text-white">
              {usage ? `${usage.ai_rewrites_used} / ${usage.ai_rewrites_limit === -1 ? '∞' : usage.ai_rewrites_limit}` : '—'}
            </p>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Resets monthly</p>
          </article>

          <article className="rf-card p-5">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Average ATS Score</p>
            <p className="mt-1.5 text-2xl font-black text-slate-900 dark:text-white">
              {avgScore !== null ? `${avgScore}%` : '—'}
            </p>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Across {analyses.length} saved analyses</p>
          </article>

          <article className="rf-card p-5">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Saved Builder Resumes</p>
            <p className="mt-1.5 text-2xl font-black text-slate-900 dark:text-white">
              {resumes.length}
              {usage && usage.saved_resumes_limit !== -1 ? ` / ${usage.saved_resumes_limit}` : ''}
            </p>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">ATS-Safe & Designed PDFs</p>
          </article>
        </section>

        {/* Built Resumes */}
        <section className="mt-8 rf-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">My Built Resumes</h2>
            <Link to="/builder" className="text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
              + Open Builder
            </Link>
          </div>
          {loading ? (
            <p className="p-6 text-sm text-slate-500">Loading resumes…</p>
          ) : resumes.length === 0 ? (
            <div className="p-8 text-center">
              <FileText className="mx-auto size-8 text-slate-400" />
              <p className="mt-2 font-semibold text-slate-800 dark:text-slate-200">No builder resumes yet</p>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Use our 8-step beginner wizard to create a clean, ATS-friendly resume from scratch.
              </p>
              <Link to="/builder" className="rf-btn-primary mt-4">Create beginner resume</Link>
            </div>
          ) : (
            <div className="grid gap-4 p-5 md:grid-cols-2 lg:grid-cols-3">
              {resumes.map((r) => (
                <article key={r.id} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800 dark:bg-slate-950/60">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-slate-900 dark:text-white">{r.title}</h3>
                      <p className="text-xs text-slate-500 dark:text-slate-400">{r.target_role} · {r.template}</p>
                    </div>
                    <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                      {r.source}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-500">Updated {displayDate(r.updated_at)}</p>
                  <div className="mt-4 flex flex-wrap gap-2">
                    <button type="button" onClick={() => navigate(`/builder/${r.id}`)} className="rf-btn-secondary px-2.5 py-1.5 text-xs">
                      <Pencil className="size-3.5" /> Edit
                    </button>
                    <button type="button" onClick={() => duplicateResume(r.id)} className="rf-btn-secondary px-2.5 py-1.5 text-xs">
                      <Copy className="size-3.5" /> Duplicate
                    </button>
                    <button type="button" onClick={() => downloadPdf(r.id, 'ats_safe', r.title)} className="rf-btn-secondary px-2.5 py-1.5 text-xs">
                      <Download className="size-3.5" /> ATS PDF
                    </button>
                    <button type="button" onClick={() => removeResume(r.id)} className="rf-btn-secondary px-2.5 py-1.5 text-xs text-rose-600 hover:border-rose-300 dark:text-rose-400">
                      <Trash2 className="size-3.5" />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {/* Analysis History */}
        <section className="mt-8 rf-card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-4 dark:border-slate-800">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">ATS Analysis History</h2>
          </div>
          {loading ? (
            <p className="p-6 text-sm text-slate-500">Loading analyses…</p>
          ) : analyses.length === 0 ? (
            <div className="p-10 text-center">
              <p className="font-semibold text-slate-800 dark:text-slate-200">No analyses yet</p>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Upload your resume PDF and paste a job description to see your ATS score.
              </p>
              <Link to="/analyze" className="rf-btn-primary mt-4">Run first analysis</Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950 dark:text-slate-400">
                  <tr>
                    <th className="px-5 py-3">Date</th>
                    <th className="px-5 py-3">Job Title</th>
                    <th className="px-5 py-3">Source</th>
                    <th className="px-5 py-3">ATS Score</th>
                    <th className="px-5 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {analyses.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                      <td className="px-5 py-4 text-slate-500 dark:text-slate-400">{displayDate(item.created_at)}</td>
                      <td className="px-5 py-4 font-semibold text-slate-900 dark:text-white">{item.job_title}</td>
                      <td className="px-5 py-4 capitalize text-slate-500 dark:text-slate-400">{item.source}</td>
                      <td className="px-5 py-4">
                        <span className={`rounded-full px-3 py-1 text-xs font-bold ${scoreBadge(item.ats_score)}`}>
                          {item.ats_score}/100
                        </span>
                      </td>
                      <td className="px-5 py-4">
                        <div className="flex gap-2">
                          <Link to={`/analyses/${item.id}`} className="rf-btn-secondary px-3 py-1.5 text-xs">
                            Open
                          </Link>
                          <button
                            type="button"
                            onClick={() => removeAnalysis(item.id)}
                            className="rf-btn-secondary px-3 py-1.5 text-xs text-rose-600 dark:text-rose-400"
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </PageLayout>
  )
}
