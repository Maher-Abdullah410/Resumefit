import { AlertTriangle, Download } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { api, triggerBlobDownload } from '../services/api.js'

export default function Rewrite() {
  const { analysisId } = useParams()
  const [analysis, setAnalysis] = useState(null)
  const [selectedLine, setSelectedLine] = useState(null)
  const [suggestions, setSuggestions] = useState({})
  const [flags, setFlags] = useState({})
  const [accepted, setAccepted] = useState({})
  const [loadingLine, setLoadingLine] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .getAnalysis(analysisId)
      .then(setAnalysis)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [analysisId])

  const lines = useMemo(() => (analysis ? analysis.resume_text.split(/\r?\n/) : []), [analysis])
  const candidateLines = useMemo(
    () => lines.map((text, index) => ({ text: text.trim(), index })).filter(({ text }) => text.length >= 12),
    [lines]
  )

  const generate = async (index) => {
    setError('')
    setLoadingLine(index)
    try {
      const result = await api.rewriteBullet(analysisId, lines[index].trim())
      setSuggestions((items) => ({ ...items, [index]: result.suggestion }))
      setFlags((items) => ({ ...items, [index]: result.hallucination_flags || [] }))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingLine(null)
    }
  }

  const downloadPdf = async () => {
    try {
      const blob = await api.downloadAnalysisPdf(analysisId)
      triggerBlobDownload(blob, `ResumeFit-Tailored-${analysisId}.pdf`)
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading) return <PageLayout><p className="mx-auto max-w-7xl px-4 py-12 text-slate-500">Loading resume…</p></PageLayout>
  if (!analysis) return <PageLayout><div className="mx-auto max-w-3xl px-4 py-16"><h1 className="text-2xl font-bold">Resume unavailable</h1><Link to="/dashboard" className="rf-btn-secondary mt-4">Back to dashboard</Link></div></PageLayout>

  return (
    <PageLayout>
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <Link to={`/analyses/${analysis.id}`} className="text-xs font-semibold text-indigo-600 hover:underline">
              ← Back to results
            </Link>
            <h1 className="mt-2 text-3xl font-black tracking-tight text-slate-900 dark:text-white">
              AI Bullet Rewrite Workspace
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Select a resume line to tailor it for <span className="font-semibold">{analysis.job_title}</span> without inventing facts.
            </p>
          </div>
          <div className="rounded-xl bg-indigo-50 px-4 py-2 text-sm font-bold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
            ATS estimate: {analysis.ats_score} / 100
          </div>
        </div>

        {error && <p role="alert" className="mt-5 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}

        <div className="mt-8 grid gap-6 lg:grid-cols-2">
          <section className="space-y-3">
            <h2 className="text-lg font-bold">Original resume lines</h2>
            {candidateLines.map(({ index, text }) => (
              <button
                key={index}
                type="button"
                onClick={() => setSelectedLine(index)}
                className={`block w-full rounded-xl border p-4 text-left text-sm transition ${
                  selectedLine === index
                    ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950/40'
                    : 'rf-card hover:border-indigo-300'
                }`}
              >
                <span className="block text-[11px] font-bold uppercase text-slate-400">Line {index + 1}</span>
                <span className="mt-1 block">{accepted[index] || text}</span>
              </button>
            ))}
          </section>

          <section>
            <h2 className="mb-3 text-lg font-bold">AI Suggestion</h2>
            {selectedLine === null ? (
              <div className="rf-card p-8 text-sm text-slate-500">Select a line on the left to rewrite it.</div>
            ) : (
              <div className="rf-card space-y-4 p-6">
                <div>
                  <p className="text-xs font-bold uppercase text-slate-400">Original</p>
                  <p className="mt-1 text-sm">{lines[selectedLine].trim()}</p>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold uppercase text-slate-400">Rewritten (Editable)</label>
                  <textarea
                    rows={5}
                    className="rf-input"
                    value={suggestions[selectedLine] || ''}
                    onChange={(e) => setSuggestions((items) => ({ ...items, [selectedLine]: e.target.value }))}
                  />
                </div>
                {flags[selectedLine]?.length > 0 && (
                  <div className="flex items-start gap-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
                    <AlertTriangle className="mt-0.5 size-4 shrink-0" />
                    <span>{flags[selectedLine].join(' · ')}</span>
                  </div>
                )}
                <div className="flex flex-wrap gap-2">
                  <button type="button" onClick={() => generate(selectedLine)} disabled={loadingLine !== null} className="rf-btn-primary text-xs">
                    {loadingLine === selectedLine ? 'Generating…' : 'Suggest rewrite'}
                  </button>
                  <button
                    type="button"
                    onClick={() => setAccepted((items) => ({ ...items, [selectedLine]: suggestions[selectedLine] }))}
                    disabled={!suggestions[selectedLine]?.trim()}
                    className="rf-btn-secondary text-xs"
                  >
                    Accept
                  </button>
                </div>
              </div>
            )}
          </section>
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          <button type="button" onClick={downloadPdf} className="rf-btn-primary">
            <Download className="size-4" /> Download Tailored PDF
          </button>
          <Link to={`/analyses/${analysis.id}`} className="rf-btn-secondary">Back to Results</Link>
        </div>
      </div>
    </PageLayout>
  )
}
