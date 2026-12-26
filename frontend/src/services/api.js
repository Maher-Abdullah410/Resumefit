let accessToken = null
export const setAccessToken = (t) => {
  accessToken = t
}
export const getAccessToken = () => accessToken

const API_UNAVAILABLE_MESSAGE =
  'ResumeFit API is unavailable. Make sure the backend is running and try again.'

async function request(path, { method = 'GET', body, retry = true, responseType = 'json' } = {}) {
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData
  let res
  try {
    res = await fetch(`/api/v1${path}`, {
      method,
      credentials: 'include',
      headers: {
        ...(body && !isFormData ? { 'Content-Type': 'application/json' } : {}),
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
    })
  } catch {
    throw new Error(API_UNAVAILABLE_MESSAGE)
  }

  if (res.status === 401 && retry && path !== '/auth/refresh' && path !== '/auth/login') {
    let r
    try {
      r = await fetch('/api/v1/auth/refresh', { method: 'POST', credentials: 'include' })
    } catch {
      throw new Error(API_UNAVAILABLE_MESSAGE)
    }
    if (r.ok) {
      accessToken = (await r.json()).access_token
      return request(path, { method, body, retry: false, responseType })
    }
  }

  if (res.status === 204) return null

  if (responseType === 'blob') {
    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}))
      const message = errJson?.error?.message || `Download failed (${res.status}).`
      throw Object.assign(new Error(message), { status: res.status, code: errJson?.error?.code })
    }
    return res.blob()
  }

  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const message =
      data?.error?.message ||
      (res.status >= 500 ? API_UNAVAILABLE_MESSAGE : `Request failed (${res.status}).`)
    throw Object.assign(new Error(message), {
      status: res.status,
      code: data?.error?.code,
      details: data?.error?.details || [],
    })
  }
  return data
}

export const api = {
  // Auth & 2FA
  register: (b) => request('/auth/register', { method: 'POST', body: b }),
  login: (b) => request('/auth/login', { method: 'POST', body: b }),
  refresh: () => request('/auth/refresh', { method: 'POST' }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  forgotPassword: (email) => request('/auth/forgot-password', { method: 'POST', body: { email } }),
  resetPassword: (token, new_password) =>
    request('/auth/reset-password', { method: 'POST', body: { token, new_password } }),
  setup2fa: () => request('/auth/2fa/setup', { method: 'POST' }),
  verify2fa: (code) => request('/auth/2fa/verify', { method: 'POST', body: { code } }),
  disable2fa: (code) => request('/auth/2fa/disable', { method: 'POST', body: { code } }),

  // User Profile
  me: () => request('/users/me'),
  updateProfile: (full_name) => request('/users/me', { method: 'PATCH', body: { full_name } }),
  changePassword: (current_password, new_password) =>
    request('/users/me/change-password', { method: 'POST', body: { current_password, new_password } }),
  deleteAccount: (password) => request('/users/me', { method: 'DELETE', body: { password } }),

  // Resumes / PDF Extraction
  extractResume: (file) => {
    const body = new FormData()
    body.append('file', file)
    return request('/resumes/extract-pdf', { method: 'POST', body })
  },
  importPdfToBuilder: (payload) => request('/resumes/import-to-builder', { method: 'POST', body: payload }),

  // Analyses & ATS
  extractKeywords: (job_description) =>
    request('/analyses/extract-keywords', { method: 'POST', body: { job_description } }),
  listAnalyses: () => request('/analyses'),
  createAnalysis: (body) => request('/analyses', { method: 'POST', body }),
  getAnalysis: (id) => request(`/analyses/${encodeURIComponent(id)}`),
  updateResumeTextAndRescore: (id, resume_text, custom_keywords) =>
    request(`/analyses/${encodeURIComponent(id)}/resume-text`, {
      method: 'PATCH',
      body: { resume_text, custom_keywords },
    }),
  deleteAnalysis: (id) => request(`/analyses/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  rewriteBullet: (id, bullet) =>
    request(`/analyses/${encodeURIComponent(id)}/rewrite`, { method: 'POST', body: { bullet } }),
  rewriteBulletsBatch: (id, bullets) =>
    request(`/analyses/${encodeURIComponent(id)}/rewrites`, { method: 'POST', body: { bullets } }),
  decideRewrite: (analysisId, rewriteId, status, edited_bullet = null) =>
    request(`/analyses/${encodeURIComponent(analysisId)}/rewrites/${encodeURIComponent(rewriteId)}`, {
      method: 'PATCH',
      body: { status, edited_bullet },
    }),
  generateCoverLetter: (id) => request(`/analyses/${encodeURIComponent(id)}/cover-letter`, { method: 'POST' }),
  downloadAnalysisPdf: (id) =>
    request(`/analyses/${encodeURIComponent(id)}/pdf`, { responseType: 'blob' }),

  // Resume Builder
  listBuilderResumes: () => request('/builder/resumes'),
  createBuilderResume: (body) => request('/builder/resumes', { method: 'POST', body }),
  getBuilderResume: (id) => request(`/builder/resumes/${encodeURIComponent(id)}`),
  updateBuilderResume: (id, body) => request(`/builder/resumes/${encodeURIComponent(id)}`, { method: 'PUT', body }),
  duplicateBuilderResume: (id) => request(`/builder/resumes/${encodeURIComponent(id)}/duplicate`, { method: 'POST' }),
  deleteBuilderResume: (id) => request(`/builder/resumes/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  uploadBuilderPhoto: (id, file, cropShape) => {
    const body = new FormData()
    body.append('file', file)
    body.append('crop_shape', cropShape)
    return request(`/builder/resumes/${encodeURIComponent(id)}/photo`, { method: 'POST', body })
  },
  getBuilderPhotoBlob: (id) =>
    request(`/builder/resumes/${encodeURIComponent(id)}/photo`, { responseType: 'blob' }),
  deleteBuilderPhoto: (id) => request(`/builder/resumes/${encodeURIComponent(id)}/photo`, { method: 'DELETE' }),
  sendBuilderToAnalyzer: (id, payload) =>
    request(`/builder/resumes/${encodeURIComponent(id)}/send-to-analyzer`, { method: 'POST', body: payload }),
  downloadBuilderPdf: (id, mode = 'ats_safe') =>
    request(`/builder/resumes/${encodeURIComponent(id)}/pdf?mode=${encodeURIComponent(mode)}`, {
      responseType: 'blob',
    }),
  builderAiAssist: (payload) => request('/builder/ai/assist', { method: 'POST', body: payload }),

  // Billing & Subscriptions
  listPlans: () => request('/billing/plans'),
  getUsage: () => request('/billing/usage'),
  getSubscription: () => request('/billing/subscription'),
  listPayments: () => request('/billing/payments'),
  createCheckout: (payload) => request('/billing/checkout', { method: 'POST', body: payload }),
  submitManualPayment: (planCode, referenceNote, file) => {
    const body = new FormData()
    body.append('plan_code', planCode)
    body.append('reference_note', referenceNote || '')
    body.append('file', file)
    return request('/billing/manual-payment', { method: 'POST', body })
  },
  cancelSubscription: () => request('/billing/cancel', { method: 'POST' }),
  downloadInvoicePdf: (paymentId) =>
    request(`/billing/payments/${encodeURIComponent(paymentId)}/invoice.pdf`, { responseType: 'blob' }),

  // Admin
  adminDashboard: () => request('/admin/dashboard'),
  adminListReviews: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString()
    return request(`/admin/reviews${qs ? `?${qs}` : ''}`)
  },
  adminReviewDetail: (id) => request(`/admin/reviews/${encodeURIComponent(id)}`),
  adminRevealReview: (id, reason) =>
    request(`/admin/reviews/${encodeURIComponent(id)}/reveal`, { method: 'POST', body: { reason } }),
  adminUpdateReviewStatus: (id, review_status, admin_note) =>
    request(`/admin/reviews/${encodeURIComponent(id)}/status`, {
      method: 'PATCH',
      body: { review_status, admin_note },
    }),
  adminAnalytics: () => request('/admin/analytics'),
  adminGetScoringConfig: () => request('/admin/scoring-config'),
  adminUpdateScoringConfig: (payload) =>
    request('/admin/scoring-config', { method: 'PUT', body: payload }),
  adminTestScoringConfig: (payload) =>
    request('/admin/scoring-config/test', { method: 'POST', body: payload }),
  adminListUsers: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString()
    return request(`/admin/users${qs ? `?${qs}` : ''}`)
  },
  adminSuspendUser: (id, is_suspended, reason) =>
    request(`/admin/users/${encodeURIComponent(id)}/suspend`, {
      method: 'PATCH',
      body: { is_suspended, reason },
    }),
  adminForcePasswordReset: (id) =>
    request(`/admin/users/${encodeURIComponent(id)}/force-password-reset`, { method: 'POST' }),
  adminDeleteUser: (id) => request(`/admin/users/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  adminListPayments: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString()
    return request(`/admin/payments${qs ? `?${qs}` : ''}`)
  },
  adminViewPaymentProof: (id) =>
    request(`/admin/payments/${encodeURIComponent(id)}/proof`, { responseType: 'blob' }),
  adminApproveManualPayment: (id, note = '') =>
    request(`/admin/payments/${encodeURIComponent(id)}/approve-manual`, { method: 'POST', body: { note } }),
  adminRejectManualPayment: (id, note = '') =>
    request(`/admin/payments/${encodeURIComponent(id)}/reject-manual`, { method: 'POST', body: { note } }),
  adminRefundPayment: (id) => request(`/admin/payments/${encodeURIComponent(id)}/refund`, { method: 'POST' }),
  adminListAuditLogs: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString()
    return request(`/admin/audit-logs${qs ? `?${qs}` : ''}`)
  },
  adminExportAuditCsv: () => request('/admin/audit-logs/export.csv', { responseType: 'blob' }),
}

export function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
