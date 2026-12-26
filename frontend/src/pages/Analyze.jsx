import { AlertTriangle, FileUp, Plus, Sparkles, Wand2, X } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { UpgradeModal } from '../components/ui/UpgradeModal.jsx'
import { api } from '../services/api.js'

const MAX_PDF_BYTES = 5 * 1024 * 1024
const MAX_JD_CHARS = 10000

export default function Analyze() {
  const navigate = useNavigate()
  const [jobTitle, setJobTitle] = useState('')
  const [resumeText, setResumeText] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [keywords, setKeywords] = useState([])
  const [newKeyword, setNewKeyword] = useState('')
  const [pdfWarning, setPdfWarning] = useState('')
  const [pdfName, setPdfName] = useState('')
  const [dragActive, setDragActive] = useState(false)
  const [extracting, setExtracting] = useState(false)
  const [extractingKw, setExtractingKw] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [upgradeMsg, setUpgradeMsg] = useState('')

  const handleFile = async (file) => {
    if (!file) return
    setError('')
    setPdfWarning('')
    if (file.type && file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please upload a valid PDF file (.pdf).')
      return
    }
    if (file.size > MAX_PDF_BYTES) {
      setError('File exceeds the 5 MB limit.')
      return
    }
    setExtracting(true)
    setPdfName(file.name)
    try {
      const res = await api.extractResume(file)
      if (res.warning) setPdfWarning(res.warning)
      if (res.text) setResumeText(res.text)
    } catch (err) {
      setError(err.message)
    } finally {
      setExtracting(false)
    }
  }

  const extractJdKeywords = async () => {
    if (jobDescription.trim().length < 20) {
      setError('Paste a job description (at least 20 characters) before extracting keywords.')
      return
    }
    setError('')
    setExtractingKw(true)
    try {
      const res = await api.extractKeywords(jobDescription)
      const combined = Array.from(new Set([...(res.skills || []), ...(res.keywords || [])]))
      setKeywords(combined)
    } catch (err) {
      setError(err.message)
    } finally {
      setExtractingKw(false)
    }
  }

  const addKeyword = () => {
    const kw = newKeyword.trim()
    if (kw.length >= 2 && !keywords.includes(kw)) {
      setKeywords((prev) => [...prev, kw])
      setNewKeyword('')
    }
  }

  const importIntoBuilder = async () => {
    if (resumeText.trim().length < 30) {
      setError('Extract or paste resume text first to import into the Resume Builder.')
      return
    }
    try {
      const created = await api.importPdfToBuilder({
        title: jobTitle.trim() || 'Imported Resume',
        target_role: jobTitle.trim() || 'Software Engineer',
        extracted_text: resumeText,
      })
      navigate(`/builder/${created.id}`)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    }
  }

  const submitAnalysis = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const created = await api.createAnalysis({
        job_title: jobTitle.trim() || 'Resume analysis',
        resume_text: resumeText,
        job_description: jobDescription,
        custom_keywords: keywords.slice(0, 30),
        source: 'uploaded',
      })
      navigate(`/analyses/${created.id}`)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <PageLayout>
      <UpgradeModal open={Boolean(upgradeMsg)} message={upgradeMsg} onClose={() => setUpgradeMsg('')} />
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
              ATS Simulator
            </p>
            <h1 className="mt-1 text-3xl font-black tracking-tight text-slate-900 dark:text-white">
              Analyze Resume vs Job Description
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Upload your PDF (up to 5 MB), preview extracted text, edit target keywords, and run a deterministic ATS simulation.
            </p>
          </div>
          {resumeText.trim().length >= 30 && (
            <button type="button" onClick={importIntoBuilder} className="rf-btn-secondary text-xs">
              <Wand2 className="size-4" />
              Import text into Builder
            </button>
          )}
        </div>

        {error && (
          <p role="alert" className="mt-5 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
            {error}
          </p>
        )}
        {pdfWarning && (
          <div role="status" className="mt-5 flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />
            <span>{pdfWarning}</span>
          </div>
        )}

        <form onSubmit={submitAnalysis} className="mt-8 grid gap-6 lg:grid-cols-2">
          {/* Left: PDF Upload + Extracted Text Preview */}
          <section className="rf-card space-y-4 p-6">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">1. Upload Resume PDF & Preview</h2>

            <div
              onDragOver={(e) => {
                e.preventDefault()
                setDragActive(true)
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault()
                setDragActive(false)
                handleFile(e.dataTransfer.files?.[0])
              }}
              className={`rounded-2xl border-2 border-dashed p-6 text-center transition ${
                dragActive
                  ? 'border-indigo-500 bg-indigo-50/70 dark:bg-indigo-950/40'
                  : 'border-slate-300 bg-slate-50/70 dark:border-slate-700 dark:bg-slate-950/50'
              }`}
            >
              <FileUp className="mx-auto size-8 text-indigo-600 dark:text-indigo-400" />
              <p className="mt-2 text-sm font-semibold text-slate-800 dark:text-slate-200">
                {extracting ? 'Extracting text with PyPDF2…' : pdfName ? `Selected: ${pdfName}` : 'Drag & drop your PDF resume here'}
              </p>
              <p className="mt-1 text-xs text-slate-500">PDF only · Max 5 MB</p>
              <label className="rf-btn-secondary mt-3 cursor-pointer text-xs">
                Choose PDF file
                <input
                  type="file"
                  accept="application/pdf,.pdf"
                  className="sr-only"
                  onChange={(e) => handleFile(e.target.files?.[0])}
                />
              </label>
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label htmlFor="resume-preview" className="text-sm font-medium">
                  Extracted Resume Text Preview (editable)
                </label>
                <span className="text-xs text-slate-400">{resumeText.length} / 30,000</span>
              </div>
              <textarea
                id="resume-preview"
                rows={12}
                required
                minLength={100}
                maxLength={30000}
                className="rf-input font-mono text-xs leading-5"
                value={resumeText}
                onChange={(e) => setResumeText(e.target.value)}
                placeholder="Extracted PDF text appears here, or paste your resume text (minimum 100 characters)..."
              />
            </div>
          </section>

          {/* Right: Job Description + Editable Keywords */}
          <section className="rf-card space-y-4 p-6">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">2. Job Description & Target Keywords</h2>

            <div>
              <label htmlFor="job-title" className="mb-1 block text-sm font-medium">Target Job Title</label>
              <input
                id="job-title"
                className="rf-input"
                maxLength={120}
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                placeholder="e.g. Junior Full-Stack Developer"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label htmlFor="jd-text" className="text-sm font-medium">Job Description</label>
                <span className="text-xs text-slate-400">{jobDescription.length} / 10,000</span>
              </div>
              <textarea
                id="jd-text"
                rows={8}
                required
                minLength={50}
                maxLength={MAX_JD_CHARS}
                className="rf-input text-sm leading-6"
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                placeholder="Paste the job posting requirements here (max 10,000 characters)..."
              />
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 dark:border-slate-800 dark:bg-slate-950/60">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                  Editable Skills & Keywords ({keywords.length})
                </p>
                <button
                  type="button"
                  onClick={extractJdKeywords}
                  disabled={extractingKw}
                  className="text-xs font-bold text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  {extractingKw ? 'Extracting…' : 'Auto-extract from JD'}
                </button>
              </div>

              <div className="mt-3 flex gap-2">
                <input
                  className="rf-input py-1.5 text-xs"
                  value={newKeyword}
                  onChange={(e) => setNewKeyword(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addKeyword())}
                  placeholder="Add custom keyword (e.g. Docker)"
                />
                <button type="button" onClick={addKeyword} className="rf-btn-secondary px-3 py-1.5 text-xs">
                  <Plus className="size-3.5" /> Add
                </button>
              </div>

              {keywords.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {keywords.map((kw) => (
                    <span
                      key={kw}
                      className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300"
                    >
                      {kw}
                      <button
                        type="button"
                        onClick={() => setKeywords((prev) => prev.filter((k) => k !== kw))}
                        aria-label={`Remove ${kw}`}
                      >
                        <X className="size-3" />
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>

            <button type="submit" disabled={submitting} className="rf-btn-primary w-full py-3 text-base">
              <Sparkles className="size-4" />
              {submitting ? 'Running ATS Simulation…' : 'Analyze Resume'}
            </button>
            <p className="text-center text-xs text-slate-500">
              ATS score is a deterministic estimate, not a hiring guarantee.
            </p>
          </section>
        </form>
      </div>
    </PageLayout>
  )
}
