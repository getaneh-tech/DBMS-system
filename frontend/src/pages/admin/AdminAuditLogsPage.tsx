import { useState } from 'react';
import { LuSearch } from 'react-icons/lu';
import { useListAuditLogsQuery } from '@/api/phase1Api';

export function AdminAuditLogsPage() {
  const [search, setSearch] = useState('');
  const [outcome, setOutcome] = useState('');
  const { data, isLoading, isError } = useListAuditLogsQuery({ page_size: 100 });

  const logs = (data?.data?.results ?? []).filter((log) => {
    const matchesOutcome = !outcome || log.outcome === outcome;
    const q = search.trim().toLowerCase();
    const matchesSearch =
      !q ||
      log.actor_email.toLowerCase().includes(q) ||
      log.action.toLowerCase().includes(q) ||
      log.resource_type.toLowerCase().includes(q);
    return matchesOutcome && matchesSearch;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Platform Audit Logs</h1>
          <p className="text-sm text-slate-500">
            Immutable security, governance, and administrative activity trail.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center rounded-lg border border-slate-200 bg-white px-3 py-1.5">
            <LuSearch className="mr-2 h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search actor or action..."
              className="text-sm focus:outline-none"
            />
          </div>
          <select
            aria-label="Filter by outcome"
            value={outcome}
            onChange={(e) => setOutcome(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Outcomes</option>
            <option value="success">Success</option>
            <option value="denied">Denied</option>
            <option value="failure">Failure</option>
          </select>
        </div>
      </div>

      {isLoading && <p className="text-sm text-slate-500">Loading audit logs...</p>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load audit logs.
        </div>
      )}

      {!isLoading && !isError && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">Outcome</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-xs font-medium text-slate-800">
                    {log.actor_email || 'System'}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-900">{log.action}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{log.resource_type}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                        log.outcome === 'success'
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {log.outcome}
                    </span>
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
