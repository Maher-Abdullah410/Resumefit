import { AlertTriangle, Check, Download, Edit3, RefreshCw, Sparkles, Wand2, X } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { ScoreGauge } from '../components/ui/ScoreGauge.jsx'
import { UpgradeModal } from '../components/ui/UpgradeModal.jsx'
import { api, triggerBlobDownload } from '../services/api.js'

function BreakdownBar({ label, score, weightLabel }) {
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs font-semibold">
        <span className="text-slate-700 dark:text-slate-300">
          {label} <span className="font-normal text-slate-400">({weightLabel})</span>
        </span>
        <span className="text-slate-900 dark:text-white">{score}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
        <div
          className="h-full rounded-full bg-indigo-600 transition-all duration-500 dark:bg-indigo-400"
          style={{ width: `${score}%` }}
        />
      </div>
    </div>
  )
}

function ChipGroup({ title, items, variant }) {
  const cls =
    variant === 'matched'
      ? 'bg-emerald-50 text-emerald-800 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800'
      : 'bg-rose-50 text-rose-800 border-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800'
  return (
    <div>
      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
        {title} ({items.length})
      </h3>
      {items.length ? (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {items.map((item) => (
            <span key={item} className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
              {item}
            </span>
          ))}
        </div>
      ) : (
        <p className="mt-1.5 text-xs text-slate-400">None</p>
      )}
    </div>
  )
}

export default function Results() {
  const { analysisId } = useParams()
  const [analysis, setAnalysis] = useState(null)
  const [resumeDraft, setResumeDraft] = useState('')
  const [selectedBullets, setSelectedBullets] = useState([])
  const [editingRewriteId, setEditingRewriteId] = useState(null)
  const [editingText, setEditingText] = useState('')
  const [coverLetter, setCoverLetter] = useState('')
  const [loading, setLoading] = useState(true)
  const [rescoring, setRescoring] = useState(false)
  const [rewriting, setRewriting] = useState(false)
  const [coverLoading, setCoverLoading] = useState(false)
  const [error, setError] = useState('')
  const [upgradeMsg, setUpgradeMsg] = useState('')

  useEffect(() => {
    api
      .getAnalysis(analysisId)
      .then((d) => {
        setAnalysis(d)
        setResumeDraft(d.resume_text || '')
        setCoverLetter(d.cover_letter_draft || '')
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [analysisId])

  const bulletCandidates = useMemo(() => {
    if (!resumeDraft) return []
    return resumeDraft
      .splitlines?.()
      || resumeDraft
        .split(/\r?\n/)
        .map((ln) => ln.replace(/^[-*•]\s*/, '').trim())
        .filter((ln) => ln.length >= 18)
        .slice(0, 25)
  }, [resumeDraft])

  const toggleBullet = (bullet) => {
    setSelectedBullets((prev) => {
      if (prev.includes(bullet)) return prev.filter((b) => b !== bullet)
      if (prev.length >= 10) return prev
      return [...prev, bullet]
    })
  }

  const refreshScore = async () => {
    setError('')
    setRescoring(true)
    try {
      const updated = await api.updateResumeTextAndRescore(analysisId, resumeDraft)
      setAnalysis(updated)
    } catch (err) {
      setError(err.message)
    } finally {
      setRescoring(false)
    }
  }

  const runBatchRewrite = async () => {
    if (!selectedBullets.length) return
    setError('')
    setRewriting(true)
    try {
      const created = await api.rewriteBulletsBatch(analysisId, selectedBullets)
      setAnalysis((prev) => ({ ...prev, rewrites: [...(prev.rewrites || []), ...created] }))
      setSelectedBullets([])
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    } finally {
      setRewriting(false)
    }
  }

  const decideRewrite = async (rewriteId, status, editedBullet = null) => {
    try {
      const updated = await api.decideRewrite(analysisId, rewriteId, status, editedBullet)
      setAnalysis((prev) => ({
        ...prev,
        rewrites: prev.rewrites.map((r) => (r.id === rewriteId ? updated : r)),
      }))
      if (status === 'accepted' || status === 'edited') {
        const replacement = updated.edited_bullet || updated.rewritten_bullet
        if (resumeDraft.includes(updated.original_bullet)) {
          setResumeDraft((txt) => txt.replace(updated.original_bullet, replacement))
        }
      }
      setEditingRewriteId(null)
    } catch (err) {
      setError(err.message)
    }
  }

  const createCoverLetter = async () => {
    setError('')
    setCoverLoading(true)
    try {
      const res = await api.generateCoverLetter(analysisId)
      setCoverLetter(res.cover_letter)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    } finally {
      setCoverLoading(false)
    }
  }

  const exportPdf = async () => {
    try {
      const blob = await api.downloadAnalysisPdf(analysisId)
      triggerBlobDownload(blob, `ResumeFit-Tailored-${analysisId}.pdf`)
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading) return <PageLayout><p className="mx-auto max-w-7xl px-4 py-12 text-slate-500">Loading analysis…</p></PageLayout>
  if (!analysis) {
    return (
      <PageLayout>
        <div className="mx-auto max-w-3xl px-4 py-16">
          <h1 className="text-2xl font-bold">Analysis unavailable</h1>
          <p className="mt-2 text-sm text-rose-600">{error || 'Not found.'}</p>
          <Link to="/dashboard" className="rf-btn-secondary mt-4">Back to Dashboard</Link>
        </div>
      </PageLayout>
    )
  }

  const matchedAll = [...(analysis.matched_skills || []), ...(analysis.matched_keywords || [])]
  const missingAll = [...(analysis.missing_skills || []), ...(analysis.missing_keywords || [])]

  return (
    <PageLayout>
      <UpgradeModal open={Boolean(upgradeMsg)} message={upgradeMsg} onClose={() => setUpgradeMsg('')} />
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <Link to="/dashboard" className="text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
              ← Back to Dashboard
            </Link>
            <h1 className="mt-2 text-3xl font-black tracking-tight text-slate-900 dark:text-white">
              {analysis.job_title}
            </h1>
            <p className="mt-1 text-xs text-slate-500">
              ATS scores are deterministic preparation estimates, not hiring guarantees.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button type="button" onClick={createCoverLetter} disabled={coverLoading} className="rf-btn-secondary">
              <Sparkles className="size-4" />
              {coverLoading ? 'Generating…' : 'Cover letter (Pro)'}
            </button>
            <button type="button" onClick={exportPdf} className="rf-btn-primary">
              <Download className="size-4" />
              Export Tailored PDF
            </button>
          </div>
        </div>

        {error && <p role="alert" className="mt-5 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
        {analysis.suggestions_error && (
          <div className="mt-5 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
            Deterministic ATS score saved. AI suggestions could not be generated: {analysis.suggestions_error}
          </div>
        )}

        {/* Score Breakdown & Keyword Gap */}
        <div className="mt-8 grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
          <section className="rf-card p-6">
            <div className="flex flex-wrap items-center gap-6">
              <ScoreGauge score={analysis.ats_score} size={124} />
              <div className="flex-1 space-y-3">
                <BreakdownBar label="Keyword Match" score={analysis.keyword_score} weightLabel="50%" />
                <BreakdownBar label="Formatting" score={analysis.formatting_score} weightLabel="25%" />
                <BreakdownBar label="Section Completeness" score={analysis.completeness_score} weightLabel="25%" />
              </div>
            </div>

            {analysis.deductions?.length > 0 && (
              <div className="mt-6 border-t border-slate-100 pt-4 dark:border-slate-800">
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">Score Deductions & Fixes</h2>
                <ul className="mt-2.5 space-y-2 text-xs">
                  {analysis.deductions.map((d, i) => (
                    <li key={i} className="rounded-lg bg-slate-50 p-2.5 dark:bg-slate-950">
                      <span className="font-bold text-rose-600 dark:text-rose-400">-{d.points_lost} pts ({d.category}): </span>
                      <span className="text-slate-700 dark:text-slate-300">{d.reason}</span>
                      <p className="mt-0.5 text-indigo-600 dark:text-indigo-400">Fix: {d.fix}</p>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <section className="rf-card space-y-6 p-6">
            <ChipGroup title="Matched Keywords & Skills" items={matchedAll} variant="matched" />
            <ChipGroup title="Missing Keywords & Skills" items={missingAll} variant="missing" />
            {analysis.suggestions?.length > 0 && (
              <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">AI Improvement Suggestions</h3>
                <ul className="mt-2 space-y-1.5 text-sm text-slate-700 dark:text-slate-300">
                  {analysis.suggestions.map((s, idx) => (
                    <li key={idx}>• {s}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        </div>

        {/* Live Resume Editor + Refresh Score (FR-15) */}
        <section className="mt-6 rf-card p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">Live Resume Editor & Real-Time Re-Score</h2>
              <p className="text-xs text-slate-500">Edit your resume text below and click Refresh Score to immediately recalculate your ATS match.</p>
            </div>
            <button type="button" onClick={refreshScore} disabled={rescoring} className="rf-btn-primary text-xs">
              <RefreshCw className={`size-3.5 ${rescoring ? 'animate-spin' : ''}`} />
              {rescoring ? 'Refreshing…' : 'Refresh ATS Score'}
            </button>
          </div>
          <textarea
            rows={8}
            className="rf-input mt-4 font-mono text-xs leading-5"
            value={resumeDraft}
            onChange={(e) => setResumeDraft(e.target.value)}
          />
        </section>

        {/* Bullet Selection & Side-by-Side AI Rewrites (FR-16..FR-19) */}
        <section className="mt-6 rf-card p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">AI Bullet Rewriter (No Invented Facts)</h2>
              <p className="text-xs text-slate-500">Select up to 10 resume lines ({selectedBullets.length}/10 selected) to rewrite aligned to the job description.</p>
            </div>
            <button
              type="button"
              onClick={runBatchRewrite}
              disabled={rewriting || selectedBullets.length === 0}
              className="rf-btn-primary text-xs"
            >
              <Wand2 className="size-3.5" />
              {rewriting ? 'Rewriting (up to 10s)…' : `Rewrite ${selectedBullets.length || ''} Selected`}
            </button>
          </div>

          <div className="mt-4 max-h-52 space-y-1.5 overflow-y-auto rounded-xl border border-slate-200 p-3 dark:border-slate-800">
            {bulletCandidates.map((b, i) => {
              const checked = selectedBullets.includes(b)
              return (
                <label key={i} className="flex cursor-pointer items-start gap-2.5 rounded-lg p-1.5 text-xs hover:bg-slate-50 dark:hover:bg-slate-800/60">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleBullet(b)}
                    className="mt-0.5 size-4 rounded border-slate-300 text-indigo-600"
                  />
                  <span className="text-slate-700 dark:text-slate-300">{b}</span>
                </label>
              )
            })}
          </div>

          {analysis.rewrites?.length > 0 && (
            <div className="mt-6 space-y-4">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">Side-by-Side Comparison</h3>
              {analysis.rewrites.map((rw) => (
                <div key={rw.id} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800 dark:bg-slate-950/60">
                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <p className="text-[11px] font-bold uppercase text-slate-400">Original</p>
                      <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{rw.original_bullet}</p>
                    </div>
                    <div>
                      <p className="text-[11px] font-bold uppercase text-indigo-600 dark:text-indigo-400">
                        Rewritten ({rw.status})
                      </p>
                      {editingRewriteId === rw.id ? (
                        <div className="mt-1 space-y-2">
                          <textarea
                            rows={3}
                            className="rf-input text-sm"
                            value={editingText}
                            onChange={(e) => setEditingText(e.target.value)}
                          />
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => decideRewrite(rw.id, 'edited', editingText)}
                              className="rf-btn-primary px-3 py-1 text-xs"
                            >
                              Save edit
                            </button>
                            <button type="button" onClick={() => setEditingRewriteId(null)} className="rf-btn-secondary px-3 py-1 text-xs">
                              Cancel
                            </button>
                          </div>
                        </div>
                      ) : (
                        <p className="mt-1 text-sm font-medium text-slate-900 dark:text-white">
                          {rw.edited_bullet || rw.rewritten_bullet}
                        </p>
                      )}
                    </div>
                  </div>

                  {rw.hallucination_flags?.length > 0 && (
                    <div className="mt-3 flex items-start gap-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:bg-amber-950/50 dark:text-amber-200">
                      <AlertTriangle className="mt-0.5 size-4 shrink-0" />
                      <div>
                        <span className="font-bold">Fact-check alert: </span>
                        {rw.hallucination_flags.join(' · ')}
                      </div>
                    </div>
                  )}

                  <div className="mt-3 flex flex-wrap gap-2">
                    <button type="button" onClick={() => decideRewrite(rw.id, 'accepted')} className="rf-btn-secondary px-3 py-1 text-xs text-emerald-700 dark:text-emerald-300">
                      <Check className="size-3.5" /> Accept
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setEditingRewriteId(rw.id)
                        setEditingText(rw.edited_bullet || rw.rewritten_bullet)
                      }}
                      className="rf-btn-secondary px-3 py-1 text-xs"
                    >
                      <Edit3 className="size-3.5" /> Edit
                    </button>
                    <button type="button" onClick={() => decideRewrite(rw.id, 'rejected')} className="rf-btn-secondary px-3 py-1 text-xs text-rose-600 dark:text-rose-400">
                      <X className="size-3.5" /> Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {coverLetter && (
          <section className="mt-6 rf-card p-6">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">Cover Letter Draft</h2>
            <pre className="mt-3 whitespace-pre-wrap font-sans text-sm leading-7 text-slate-700 dark:text-slate-300">
              {coverLetter}
            </pre>
          </section>
        )}
      </div>
    </PageLayout>
  )
}
