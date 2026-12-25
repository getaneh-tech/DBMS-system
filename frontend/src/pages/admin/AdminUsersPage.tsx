import { useState } from 'react';
import { LuSearch, LuShieldBan, LuUserCheck } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import { useListUsersQuery } from '@/api/phase1Api';
import { useActivateUserMutation, useSuspendUserMutation } from '@/api/platformApi';

export function AdminUsersPage() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const { data, isLoading, isError } = useListUsersQuery({ page_size: 50 });
  const [suspendUser, { isLoading: suspending }] = useSuspendUserMutation();
  const [activateUser, { isLoading: activating }] = useActivateUserMutation();
  const [feedback, setFeedback] = useState<string | null>(null);

  const users = (data?.data?.results ?? []).filter((u) => {
    const matchesStatus = !statusFilter || u.account_status === statusFilter;
    const q = search.trim().toLowerCase();
    const matchesSearch =
      !q ||
      u.email.toLowerCase().includes(q) ||
      u.first_name.toLowerCase().includes(q) ||
      u.last_name.toLowerCase().includes(q);
    return matchesStatus && matchesSearch;
  });

  const handleSuspend = async (userId: string) => {
    setFeedback(null);
    try {
      await suspendUser({ userId, reason: 'Suspended by platform administrator' }).unwrap();
      setFeedback('User account suspended and active sessions revoked.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to suspend user.');
    }
  };

  const handleActivate = async (userId: string) => {
    setFeedback(null);
    try {
      await activateUser(userId).unwrap();
      setFeedback('User account activated.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to activate user.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Platform Users</h1>
          <p className="text-sm text-slate-500">
            Manage registered platform users, verification status, and account suspension.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center rounded-lg border border-slate-200 bg-white px-3 py-1.5">
            <LuSearch className="mr-2 h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search email or name..."
              className="text-sm focus:outline-none"
            />
          </div>
          <select
            aria-label="Filter by account status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="active">Active</option>
            <option value="suspended">Suspended</option>
            <option value="pending_verification">Pending Verification</option>
          </select>
        </div>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      {isLoading && <p className="text-sm text-slate-500">Loading users...</p>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load users.
        </div>
      )}

      {!isLoading && !isError && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Verified</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {u.first_name} {u.last_name}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{u.email}</td>
                  <td className="px-4 py-3 text-xs">
                    {u.is_email_verified ? 'Verified' : 'Unverified'}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                        u.account_status === 'active'
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {u.account_status.replace('_', ' ')}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Can permission="users.update" scope="platform">
                      {u.account_status === 'suspended' ? (
                        <button
                          type="button"
                          disabled={activating}
                          onClick={() => handleActivate(u.id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1 text-xs font-semibold text-white hover:bg-emerald-700"
                        >
                          <LuUserCheck className="h-3.5 w-3.5" /> Activate
                        </button>
                      ) : (
                        <button
                          type="button"
                          disabled={suspending}
                          onClick={() => handleSuspend(u.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                        >
                          <LuShieldBan className="h-3.5 w-3.5" /> Suspend
                        </button>
                      )}
                    </Can>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
