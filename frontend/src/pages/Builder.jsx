import { AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, Download, Plus, Send, Sparkles, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { PageLayout } from '../components/SiteLayout.jsx'
import { PhotoControl } from '../components/builder/PhotoControl.jsx'
import { ResumePreview } from '../components/builder/ResumePreview.jsx'
import { UpgradeModal } from '../components/ui/UpgradeModal.jsx'
import { api, triggerBlobDownload } from '../services/api.js'

const STEPS = [
  'Personal Info',
  'Summary',
  'Education',
  'Projects',
  'Experience',
  'Skills',
  'Optional',
  'Template & Export',
]

const EMPTY_SECTIONS = {
  personal_info: { full_name: '', email: '', phone: '', city: '', github: '', linkedin: '', portfolio: '' },
  summary: '',
  education: [{ degree: '', institution: '', graduation_date: '', cgpa: '', coursework: '' }],
  projects: [{ name: '', tech_stack: '', link: '', bullets: [''] }],
  experience: [],
  skills: { languages: [], frameworks: [], databases: [], tools: [] },
  optional_sections: {
    certifications: [],
    achievements: [],
    extracurriculars: [],
    references_enabled: false,
    references: [],
  },
}

export default function Builder() {
  const { resumeId } = useParams()
  const navigate = useNavigate()
  const [id, setId] = useState(resumeId || null)
  const [step, setStep] = useState(0)
  const [title, setTitle] = useState('My Beginner Resume')
  const [targetRole, setTargetRole] = useState('Software Engineer Intern')
  const [template, setTemplate] = useState('ats_safe')
  const [includePhoto, setIncludePhoto] = useState(false)
  const [cropShape, setCropShape] = useState('circle')
  const [photoUrl, setPhotoUrl] = useState('')
  const [sections, setSections] = useState(EMPTY_SECTIONS)
  const [warnings, setWarnings] = useState([])
  const [skillInput, setSkillInput] = useState({ languages: '', frameworks: '', databases: '', tools: '' })
  const [savingStatus, setSavingStatus] = useState('')
  const [aiBusy, setAiBusy] = useState(false)
  const [aiQuestions, setAiQuestions] = useState([])
  const [uploadingPhoto, setUploadingPhoto] = useState(false)
  const [jdModalOpen, setJdModalOpen] = useState(false)
  const [jdTitle, setJdTitle] = useState('')
  const [jdText, setJdText] = useState('')
  const [error, setError] = useState('')
  const [upgradeMsg, setUpgradeMsg] = useState('')

  useEffect(() => {
    if (!resumeId) return
    api
      .getBuilderResume(resumeId)
      .then(async (r) => {
        setId(r.id)
        setTitle(r.title)
        setTargetRole(r.target_role)
        setTemplate(r.template)
        setIncludePhoto(r.include_photo)
        setSections({ ...EMPTY_SECTIONS, ...r.sections })
        setWarnings(r.warnings || [])
        if (r.photo_id) {
          try {
            const blob = await api.getBuilderPhotoBlob(r.id)
            setPhotoUrl(URL.createObjectURL(blob))
          } catch {
            // ignore
          }
        }
      })
      .catch((err) => setError(err.message))
  }, [resumeId])

  const saveDraft = async (override = {}) => {
    setSavingStatus('Saving…')
    setError('')
    const payload = {
      title: override.title ?? title,
      target_role: override.target_role ?? targetRole,
      template: override.template ?? template,
      include_photo: override.include_photo ?? includePhoto,
      sections: override.sections ?? sections,
    }
    try {
      let saved
      if (!id) {
        saved = await api.createBuilderResume(payload)
        setId(saved.id)
        window.history.replaceState(null, '', `/builder/${saved.id}`)
      } else {
        saved = await api.updateBuilderResume(id, payload)
      }
      setWarnings(saved.warnings || [])
      setSavingStatus('Saved')
      return saved
    } catch (err) {
      setSavingStatus('')
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
      return null
    }
  }

  // Gentle autosave debounce when editing an existing draft
  useEffect(() => {
    if (!id) return
    const timer = setTimeout(() => {
      saveDraft()
    }, 1400)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [title, targetRole, template, includePhoto, sections])

  const updatePersonal = (key, val) =>
    setSections((s) => ({ ...s, personal_info: { ...s.personal_info, [key]: val } }))

  const addSkillChip = (cat) => {
    const val = (skillInput[cat] || '').trim()
    if (!val) return
    setSections((s) => ({
      ...s,
      skills: { ...s.skills, [cat]: Array.from(new Set([...(s.skills[cat] || []), val])) },
    }))
    setSkillInput((prev) => ({ ...prev, [cat]: '' }))
  }

  const runAiAssist = async (mode, suppliedData, onResult) => {
    setError('')
    setAiQuestions([])
    setAiBusy(true)
    try {
      const res = await api.builderAiAssist({ mode, target_role: targetRole, supplied_data: suppliedData })
      if (res.questions?.length) setAiQuestions(res.questions)
      onResult(res)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    } finally {
      setAiBusy(false)
    }
  }

  const handlePhotoUpload = async (file, shape) => {
    const ensured = id ? { id } : await saveDraft()
    if (!ensured?.id) return
    setUploadingPhoto(true)
    try {
      await api.uploadBuilderPhoto(ensured.id, file, shape)
      const blob = await api.getBuilderPhotoBlob(ensured.id)
      setPhotoUrl(URL.createObjectURL(blob))
      setIncludePhoto(true)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    } finally {
      setUploadingPhoto(false)
    }
  }

  const handleDeletePhoto = async () => {
    if (!id) return
    await api.deleteBuilderPhoto(id)
    setPhotoUrl('')
    setIncludePhoto(false)
  }

  const handleExportPdf = async (mode) => {
    const ensured = await saveDraft()
    if (!ensured?.id) return
    try {
      const blob = await api.downloadBuilderPdf(ensured.id, mode)
      triggerBlobDownload(blob, `${title.replace(/\s+/g, '_')}_${mode}.pdf`)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    }
  }

  const handleSendToAnalyzer = async (e) => {
    e.preventDefault()
    const ensured = await saveDraft()
    if (!ensured?.id) return
    try {
      const created = await api.sendBuilderToAnalyzer(ensured.id, {
        job_title: jdTitle || targetRole,
        job_description: jdText,
      })
      navigate(`/analyses/${created.id}`)
    } catch (err) {
      if (err.status === 402) setUpgradeMsg(err.message)
      else setError(err.message)
    }
  }

  return (
    <PageLayout>
      <UpgradeModal open={Boolean(upgradeMsg)} message={upgradeMsg} onClose={() => setUpgradeMsg('')} />
      {jdModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm">
          <form onSubmit={handleSendToAnalyzer} className="rf-card w-full max-w-lg space-y-4 p-6">
            <h2 className="text-lg font-bold">Send Built Resume to ATS Analyzer</h2>
            <div>
              <label className="mb-1 block text-xs font-medium">Job Title</label>
              <input className="rf-input" value={jdTitle} onChange={(e) => setJdTitle(e.target.value)} placeholder={targetRole} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Job Description (min 50 chars)</label>
              <textarea required minLength={50} maxLength={10000} rows={6} className="rf-input" value={jdText} onChange={(e) => setJdText(e.target.value)} />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setJdModalOpen(false)} className="rf-btn-secondary">Cancel</button>
              <button type="submit" className="rf-btn-primary">Analyze Now</button>
            </div>
          </form>
        </div>
      )}

      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
              Beginner Resume Builder
            </p>
            <h1 className="text-2xl font-black text-slate-900 dark:text-white sm:text-3xl">{title}</h1>
          </div>
          <div className="flex items-center gap-3">
            {savingStatus && (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-600 dark:text-emerald-400">
                <CheckCircle2 className="size-3.5" /> {savingStatus}
              </span>
            )}
            <button type="button" onClick={() => saveDraft()} className="rf-btn-secondary text-xs">
              Save Draft
            </button>
            <button type="button" onClick={() => setJdModalOpen(true)} className="rf-btn-primary text-xs">
              <Send className="size-3.5" /> Score in Analyzer
            </button>
          </div>
        </div>

        {/* 8-Step Progress Bar */}
        <div className="mt-6 flex gap-1.5 overflow-x-auto pb-2">
          {STEPS.map((label, idx) => (
            <button
              key={label}
              type="button"
              onClick={() => setStep(idx)}
              className={`shrink-0 rounded-xl px-3 py-2 text-xs font-semibold transition ${
                step === idx
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : idx < step
                    ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                    : 'bg-white text-slate-600 border border-slate-200 dark:bg-slate-900 dark:border-slate-800 dark:text-slate-400'
              }`}
            >
              {idx + 1}. {label}
            </button>
          ))}
        </div>

        {error && <p role="alert" className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
        {aiQuestions.length > 0 && (
          <div className="mt-4 rounded-xl border border-sky-200 bg-sky-50 p-4 text-xs text-sky-900 dark:border-sky-800 dark:bg-sky-950/40 dark:text-sky-200">
            <p className="font-bold">AI needs a bit more real detail (no invented facts):</p>
            <ul className="mt-1 list-disc pl-4">
              {aiQuestions.map((q, i) => <li key={i}>{q}</li>)}
            </ul>
          </div>
        )}

        <div className="mt-6 grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
          {/* Left: Step Form */}
          <div className="rf-card space-y-5 p-6">
            {step === 0 && (
              <div className="space-y-4">
                <h2 className="text-lg font-bold">Step 1: Personal Info & Target Role</h2>
                <p className="text-xs text-slate-500">
                  Include city/country only — leave out street address, CNIC/passport, DOB, marital status, or religion.
                </p>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-medium">Resume Title</label>
                    <input className="rf-input" value={title} onChange={(e) => setTitle(e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">Target Role</label>
                    <input className="rf-input" value={targetRole} onChange={(e) => setTargetRole(e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">Full Name</label>
                    <input className="rf-input" value={sections.personal_info.full_name || ''} onChange={(e) => updatePersonal('full_name', e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">Professional Email</label>
                    <input type="email" className="rf-input" value={sections.personal_info.email || ''} onChange={(e) => updatePersonal('email', e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">Phone</label>
                    <input className="rf-input" value={sections.personal_info.phone || ''} onChange={(e) => updatePersonal('phone', e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">City</label>
                    <input className="rf-input" value={sections.personal_info.city || ''} onChange={(e) => updatePersonal('city', e.target.value)} placeholder="Lahore, PK" />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">GitHub URL</label>
                    <input className="rf-input" value={sections.personal_info.github || ''} onChange={(e) => updatePersonal('github', e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium">LinkedIn URL</label>
                    <input className="rf-input" value={sections.personal_info.linkedin || ''} onChange={(e) => updatePersonal('linkedin', e.target.value)} />
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">Portfolio Link</label>
                  <input className="rf-input" value={sections.personal_info.portfolio || ''} onChange={(e) => updatePersonal('portfolio', e.target.value)} />
                </div>
              </div>
            )}

            {step === 1 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold">Step 2: Summary / Objective</h2>
                  <button
                    type="button"
                    disabled={aiBusy}
                    onClick={() =>
                      runAiAssist('summary', {
                        education: sections.education,
                        projects: sections.projects,
                        skills: sections.skills,
                        draft: sections.summary,
                      }, (res) => {
                        if (res.content) setSections((s) => ({ ...s, summary: res.content }))
                      })
                    }
                    className="rf-btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Sparkles className="size-3.5" />
                    {aiBusy ? 'Writing…' : 'AI help me write this'}
                  </button>
                </div>
                <p className="text-xs text-slate-500">Keep it 2–3 focused sentences highlighting your degree, key technologies, and target role.</p>
                <textarea
                  rows={5}
                  className="rf-input"
                  value={sections.summary}
                  onChange={(e) => setSections((s) => ({ ...s, summary: e.target.value }))}
                  placeholder="Final-year Software Engineering student experienced in Python, React, and PostgreSQL..."
                />
              </div>
            )}

            {step === 2 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold">Step 3: Education</h2>
                  <button
                    type="button"
                    onClick={() =>
                      setSections((s) => ({
                        ...s,
                        education: [...s.education, { degree: '', institution: '', graduation_date: '', cgpa: '', coursework: '' }],
                      }))
                    }
                    className="rf-btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Plus className="size-3.5" /> Add Education
                  </button>
                </div>
                <p className="text-xs text-slate-500">Leave out high school once in university, and consider omitting CGPA if below 3.0.</p>
                {sections.education.map((ed, idx) => (
                  <div key={idx} className="space-y-3 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                    <div className="grid gap-3 sm:grid-cols-2">
                      <input className="rf-input" placeholder="Degree (e.g. BS Software Engineering)" value={ed.degree || ''} onChange={(e) => setSections((s) => ({ ...s, education: s.education.map((x, i) => (i === idx ? { ...x, degree: e.target.value } : x)) }))} />
                      <input className="rf-input" placeholder="University (e.g. PTUT)" value={ed.institution || ''} onChange={(e) => setSections((s) => ({ ...s, education: s.education.map((x, i) => (i === idx ? { ...x, institution: e.target.value } : x)) }))} />
                      <input className="rf-input" placeholder="Graduation Year (e.g. 2026)" value={ed.graduation_date || ''} onChange={(e) => setSections((s) => ({ ...s, education: s.education.map((x, i) => (i === idx ? { ...x, graduation_date: e.target.value } : x)) }))} />
                      <input className="rf-input" placeholder="CGPA (optional, e.g. 3.6/4.0)" value={ed.cgpa || ''} onChange={(e) => setSections((s) => ({ ...s, education: s.education.map((x, i) => (i === idx ? { ...x, cgpa: e.target.value } : x)) }))} />
                    </div>
                    <input className="rf-input" placeholder="Relevant Courses (e.g. DSA, DBMS, Web Engineering)" value={ed.coursework || ''} onChange={(e) => setSections((s) => ({ ...s, education: s.education.map((x, i) => (i === idx ? { ...x, coursework: e.target.value } : x)) }))} />
                  </div>
                ))}
              </div>
            )}

            {step === 3 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-bold">Step 4: Projects (Key for Beginners!)</h2>
                    <p className="text-xs text-slate-500">Placed before Experience. Use: Action verb + what you built + tech + result.</p>
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      setSections((s) => ({
                        ...s,
                        projects: [...s.projects, { name: '', tech_stack: '', link: '', bullets: [''] }],
                      }))
                    }
                    className="rf-btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Plus className="size-3.5" /> Add Project
                  </button>
                </div>
                {sections.projects.map((proj, idx) => (
                  <div key={idx} className="space-y-3 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                    <div className="grid gap-3 sm:grid-cols-3">
                      <input className="rf-input" placeholder="Project Name" value={proj.name || ''} onChange={(e) => setSections((s) => ({ ...s, projects: s.projects.map((x, i) => (i === idx ? { ...x, name: e.target.value } : x)) }))} />
                      <input className="rf-input" placeholder="Tech Stack" value={proj.tech_stack || ''} onChange={(e) => setSections((s) => ({ ...s, projects: s.projects.map((x, i) => (i === idx ? { ...x, tech_stack: e.target.value } : x)) }))} />
                      <input className="rf-input" placeholder="Live / GitHub Link" value={proj.link || ''} onChange={(e) => setSections((s) => ({ ...s, projects: s.projects.map((x, i) => (i === idx ? { ...x, link: e.target.value } : x)) }))} />
                    </div>
                    <textarea
                      rows={3}
                      className="rf-input text-xs"
                      placeholder="One bullet per line..."
                      value={(proj.bullets || []).join('\n')}
                      onChange={(e) =>
                        setSections((s) => ({
                          ...s,
                          projects: s.projects.map((x, i) => (i === idx ? { ...x, bullets: e.target.value.split('\n') } : x)),
                        }))
                      }
                    />
                    <button
                      type="button"
                      disabled={aiBusy}
                      onClick={() =>
                        runAiAssist('project_bullets', proj, (res) => {
                          if (res.items?.length) {
                            setSections((s) => ({
                              ...s,
                              projects: s.projects.map((x, i) => (i === idx ? { ...x, bullets: res.items } : x)),
                            }))
                          }
                        })
                      }
                      className="rf-btn-secondary px-3 py-1 text-xs"
                    >
                      <Sparkles className="size-3.5" /> Improve bullets with AI
                    </button>
                  </div>
                ))}
              </div>
            )}

            {step === 4 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-bold">Step 5: Experience / Internships / Hackathons</h2>
                    <p className="text-xs text-slate-500">Tip: Only add part-time jobs if they highlight teamwork, leadership, or technical impact.</p>
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      setSections((s) => ({
                        ...s,
                        experience: [...s.experience, { role: '', organization: '', dates: '', bullets: [''] }],
                      }))
                    }
                    className="rf-btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Plus className="size-3.5" /> Add Experience
                  </button>
                </div>
                {sections.experience.length === 0 && (
                  <p className="rounded-xl bg-slate-50 p-4 text-xs text-slate-500 dark:bg-slate-950">
                    No internships yet? That is completely fine for beginners — strong projects in Step 4 stand out!
                  </p>
                )}
                {sections.experience.map((exp, idx) => (
                  <div key={idx} className="space-y-3 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                    <div className="grid gap-3 sm:grid-cols-3">
                      <input className="rf-input" placeholder="Role / Internship" value={exp.role || ''} onChange={(e) => setSections((s) => ({ ...s, experience: s.experience.map((x, i) => (i === idx ? { ...x, role: e.target.value } : x)) }))} />
                      <input className="rf-input" placeholder="Organization / Hackathon" value={exp.organization || ''} onChange={(e) => setSections((s) => ({ ...s, experience: s.experience.map((x, i) => (i === idx ? { ...x, organization: e.target.value } : x)) }))} />
                      <input className="rf-input" placeholder="Dates" value={exp.dates || ''} onChange={(e) => setSections((s) => ({ ...s, experience: s.experience.map((x, i) => (i === idx ? { ...x, dates: e.target.value } : x)) }))} />
                    </div>
                    <textarea
                      rows={3}
                      className="rf-input text-xs"
                      placeholder="One bullet per line..."
                      value={(exp.bullets || []).join('\n')}
                      onChange={(e) =>
                        setSections((s) => ({
                          ...s,
                          experience: s.experience.map((x, i) => (i === idx ? { ...x, bullets: e.target.value.split('\n') } : x)),
                        }))
                      }
                    />
                  </div>
                ))}
              </div>
            )}

            {step === 5 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-bold">Step 6: Skills (Plain Chips, No Ratings)</h2>
                    <p className="text-xs text-slate-500">Group skills by category. Avoid percentages or basic tools like MS Word/Typing.</p>
                  </div>
                  <button
                    type="button"
                    disabled={aiBusy}
                    onClick={() =>
                      runAiAssist('skills', { projects: sections.projects, existing: sections.skills }, (res) => {
                        if (res.items?.length) {
                          setSections((s) => ({
                            ...s,
                            skills: { ...s.skills, tools: Array.from(new Set([...(s.skills.tools || []), ...res.items])) },
                          }))
                        }
                      })
                    }
                    className="rf-btn-secondary px-3 py-1.5 text-xs"
                  >
                    <Sparkles className="size-3.5" /> Suggest Skills
                  </button>
                </div>
                {['languages', 'frameworks', 'databases', 'tools'].map((cat) => (
                  <div key={cat}>
                    <label className="mb-1 block text-xs font-semibold capitalize">{cat}</label>
                    <div className="flex gap-2">
                      <input
                        className="rf-input py-1.5 text-xs"
                        value={skillInput[cat] || ''}
                        onChange={(e) => setSkillInput((prev) => ({ ...prev, [cat]: e.target.value }))}
                        onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addSkillChip(cat))}
                        placeholder={`Add ${cat} skill...`}
                      />
                      <button type="button" onClick={() => addSkillChip(cat)} className="rf-btn-secondary px-3 py-1.5 text-xs">
                        Add
                      </button>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {(sections.skills[cat] || []).map((item) => (
                        <span key={item} className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                          {item}
                          <button
                            type="button"
                            onClick={() =>
                              setSections((s) => ({
                                ...s,
                                skills: { ...s.skills, [cat]: s.skills[cat].filter((x) => x !== item) },
                              }))
                            }
                          >
                            <Trash2 className="size-3" />
                          </button>
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {step === 6 && (
              <div className="space-y-4">
                <h2 className="text-lg font-bold">Step 7: Optional Sections</h2>
                {['certifications', 'achievements', 'extracurriculars'].map((k) => (
                  <div key={k}>
                    <label className="mb-1 block text-xs font-semibold capitalize">{k} (one per line)</label>
                    <textarea
                      rows={2}
                      className="rf-input text-xs"
                      value={(sections.optional_sections[k] || []).join('\n')}
                      onChange={(e) =>
                        setSections((s) => ({
                          ...s,
                          optional_sections: {
                            ...s.optional_sections,
                            [k]: e.target.value.split('\n').filter((x) => x.trim()),
                          },
                        }))
                      }
                    />
                  </div>
                ))}

                <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                  <label className="flex items-center justify-between text-xs font-semibold">
                    <span>Include References (OFF by default — add only if job posting asks)</span>
                    <input
                      type="checkbox"
                      checked={Boolean(sections.optional_sections.references_enabled)}
                      onChange={(e) =>
                        setSections((s) => ({
                          ...s,
                          optional_sections: { ...s.optional_sections, references_enabled: e.target.checked },
                        }))
                      }
                      className="size-4 rounded"
                    />
                  </label>
                  {sections.optional_sections.references_enabled && (
                    <textarea
                      rows={2}
                      className="rf-input mt-3 text-xs"
                      placeholder="Name, Role, Contact (one per line)"
                      value={(sections.optional_sections.references || []).join('\n')}
                      onChange={(e) =>
                        setSections((s) => ({
                          ...s,
                          optional_sections: { ...s.optional_sections, references: e.target.value.split('\n') },
                        }))
                      }
                    />
                  )}
                </div>
              </div>
            )}

            {step === 7 && (
              <div className="space-y-5">
                <h2 className="text-lg font-bold">Step 8: Template, Photo & Export</h2>
                <div className="grid gap-3 sm:grid-cols-3">
                  {[
                    ['ats_safe', 'ATS-Safe (Free)', 'Single-column, no photo/tables'],
                    ['classic', 'Classic (Pro)', 'Clean divider & optional photo'],
                    ['modern', 'Modern (Pro)', 'Indigo accent & optional photo'],
                  ].map(([code, name, desc]) => (
                    <button
                      key={code}
                      type="button"
                      onClick={() => setTemplate(code)}
                      className={`rounded-xl border p-3 text-left transition ${
                        template === code
                          ? 'border-indigo-600 bg-indigo-50/70 dark:bg-indigo-950/50'
                          : 'border-slate-200 dark:border-slate-800'
                      }`}
                    >
                      <p className="text-xs font-bold">{name}</p>
                      <p className="mt-0.5 text-[11px] text-slate-500">{desc}</p>
                    </button>
                  ))}
                </div>

                <PhotoControl
                  includePhoto={includePhoto}
                  onToggle={setIncludePhoto}
                  cropShape={cropShape}
                  onCropChange={setCropShape}
                  photoUrl={photoUrl}
                  onUploadFile={handlePhotoUpload}
                  onDeletePhoto={handleDeletePhoto}
                  uploading={uploadingPhoto}
                />

                <div className="flex flex-wrap gap-3 pt-2">
                  <button type="button" onClick={() => handleExportPdf('ats_safe')} className="rf-btn-secondary">
                    <Download className="size-4" /> Export ATS-Safe PDF
                  </button>
                  <button type="button" onClick={() => handleExportPdf('designed')} className="rf-btn-primary">
                    <Download className="size-4" /> Export Designed PDF (Pro)
                  </button>
                </div>
              </div>
            )}

            {/* Content Rules Warnings */}
            {warnings.length > 0 && (
              <div className="space-y-2 border-t border-slate-200 pt-4 dark:border-slate-800">
                <p className="text-xs font-bold uppercase tracking-wider text-amber-600">Resume Coach Guidance</p>
                {warnings.map((w, i) => (
                  <div key={i} className="flex items-start gap-2 rounded-lg bg-amber-50 p-2.5 text-xs text-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
                    <AlertTriangle className="mt-0.5 size-3.5 shrink-0" />
                    <span>{w.message}</span>
                  </div>
                ))}
              </div>
            )}

            {/* Back / Next */}
            <div className="flex items-center justify-between border-t border-slate-200 pt-4 dark:border-slate-800">
              <button
                type="button"
                disabled={step === 0}
                onClick={() => setStep((s) => Math.max(0, s - 1))}
                className="rf-btn-secondary"
              >
                <ArrowLeft className="size-4" /> Back
              </button>
              <button
                type="button"
                disabled={step === STEPS.length - 1}
                onClick={() => {
                  saveDraft()
                  setStep((s) => Math.min(STEPS.length - 1, s + 1))
                }}
                className="rf-btn-primary"
              >
                Next <ArrowRight className="size-4" />
              </button>
            </div>
          </div>

          {/* Right: Live Preview */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-500">Live Preview ({template})</p>
              <span className="text-xs text-slate-400">Updates as you type</span>
            </div>
            <ResumePreview
              title={title}
              template={template}
              includePhoto={includePhoto}
              photoUrl={photoUrl}
              cropShape={cropShape}
              sections={sections}
            />
          </div>
        </div>
      </div>
    </PageLayout>
  )
}
