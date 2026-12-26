import { useEffect, useState } from 'react'
import { api } from '../../services/api.js'
import { AdminLayout } from './AdminLayout.jsx'

export default function AdminUsers() {
  const [data, setData] = useState({ items: [], total: 0 })
  const [search, setSearch] = useState('')
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  const load = () =>
    api
      .adminListUsers({ search })
      .then(setData)
      .catch((err) => setError(err.message))

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search])

  const toggleSuspend = async (u) => {
    const reason = window.prompt(`Reason to ${u.is_suspended ? 'reactivate' : 'suspend'} ${u.email}:`, 'Admin action')
    if (!reason) return
    try {
      await api.adminSuspendUser(u.id, !u.is_suspended, reason)
      setMsg(`${u.email} ${!u.is_suspended ? 'suspended' : 'reactivated'}.`)
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  const forceReset = async (u) => {
    try {
      await api.adminForcePasswordReset(u.id)
      setMsg(`Forced password reset link issued for ${u.email}.`)
    } catch (err) {
      setError(err.message)
    }
  }

  const removeUser = async (u) => {
    if (!window.confirm(`Delete account ${u.email} permanently?`)) return
    try {
      await api.adminDeleteUser(u.id)
      setMsg(`Deleted ${u.email}.`)
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <AdminLayout title="User Management" subtitle="Search users, inspect plans, suspend/reactivate, force password reset, or delete on request.">
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
      {msg && <p className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{msg}</p>}

      <div className="rf-card p-4">
        <input
          className="rf-input max-w-sm text-xs"
          placeholder="Search by email or name..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="rf-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Plan</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.items.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold">{u.full_name}</p>
                    <p className="text-xs text-slate-500">{u.email}</p>
                  </td>
                  <td className="px-4 py-3 text-xs uppercase">{u.role}</td>
                  <td className="px-4 py-3 text-xs">{u.plan_name}</td>
                  <td className="px-4 py-3 text-xs">
                    {u.is_suspended ? (
                      <span className="rounded-full bg-rose-50 px-2.5 py-0.5 font-semibold text-rose-700">Suspended</span>
                    ) : (
                      <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 font-semibold text-emerald-700">Active</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      <button type="button" onClick={() => toggleSuspend(u)} className="rf-btn-secondary px-2.5 py-1 text-xs">
                        {u.is_suspended ? 'Reactivate' : 'Suspend'}
                      </button>
                      <button type="button" onClick={() => forceReset(u)} className="rf-btn-secondary px-2.5 py-1 text-xs">
                        Force Reset
                      </button>
                      <button type="button" onClick={() => removeUser(u)} className="rf-btn-secondary px-2.5 py-1 text-xs text-rose-600">
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AdminLayout>
  )
}
