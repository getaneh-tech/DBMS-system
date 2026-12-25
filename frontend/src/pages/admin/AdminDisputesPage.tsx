import { useState } from 'react';
import { LuGavel } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import {
  useGetPlatformDisputesQuery,
  useResolvePlatformDisputeMutation,
} from '@/api/platformApi';

export function AdminDisputesPage() {
  const [statusFilter, setStatusFilter] = useState('');
  const { data, isLoading, isError } = useGetPlatformDisputesQuery(statusFilter || undefined);
  const [resolveDispute, { isLoading: resolving }] = useResolvePlatformDisputeMutation();
  const [notesById, setNotesById] = useState<Record<string, string>>({});
  const [feedback, setFeedback] = useState<string | null>(null);

  const disputes = data?.data ?? [];

  const handleAction = async (
    disputeId: string,
    status: 'under_review' | 'resolved' | 'dismissed',
  ) => {
    setFeedback(null);
    try {
      await resolveDispute({
        disputeId,
        status,
        resolution_notes: notesById[disputeId] ?? '',
      }).unwrap();
      setFeedback(`Dispute marked as ${status.replace('_', ' ')}.`);
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to update dispute.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Dispute Management</h1>
          <p className="text-sm text-slate-500">
            Review and resolve escalated marketplace and vendor disputes.
          </p>
        </div>
        <select
          aria-label="Filter disputes by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="under_review">Under Review</option>
          <option value="resolved">Resolved</option>
          <option value="dismissed">Dismissed</option>
        </select>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      {isLoading && <p className="text-sm text-slate-500">Loading disputes...</p>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load disputes.
        </div>
      )}

      {!isLoading && !isError && disputes.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center">
          <LuGavel className="mx-auto h-9 w-9 text-slate-300" />
          <p className="mt-2 text-sm font-medium text-slate-700">No disputes found</p>
          <p className="text-xs text-slate-500">Escalated disputes will appear here for review.</p>
        </div>
      )}

      <div className="space-y-4">
        {disputes.map((d) => {
          const isFinal = d.status === 'resolved' || d.status === 'dismissed';
          return (
            <div key={d.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-slate-900">
                    {d.reference_number}
                  </span>
                  <span className="ml-2 text-sm font-semibold text-slate-900">{d.subject}</span>
                </div>
                <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-blue-700">
                  {d.status.replace('_', ' ')}
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">{d.description}</p>
              <p className="mt-1 text-xs text-slate-500">
                Opened by {d.opened_by_email}
                {d.tenant_name && ` • Tenant: ${d.tenant_name}`}
                {d.seller_order_number && ` • Order: ${d.seller_order_number}`}
              </p>

              {!isFinal ? (
                <Can permission="platform.disputes.manage" scope="platform">
                  <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                    <input
                      type="text"
                      value={notesById[d.id] ?? ''}
                      onChange={(e) =>
                        setNotesById((prev) => ({ ...prev, [d.id]: e.target.value }))
                      }
                      placeholder="Resolution notes..."
                      className="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
                    />
                    <button
                      type="button"
                      disabled={resolving}
                      onClick={() => handleAction(d.id, 'resolved')}
                      className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                    >
                      Resolve
                    </button>
                    <button
                      type="button"
                      disabled={resolving}
                      onClick={() => handleAction(d.id, 'dismissed')}
                      className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      Dismiss
                    </button>
                  </div>
                </Can>
              ) : (
                d.resolution_notes && (
                  <p className="mt-3 rounded-lg bg-slate-50 p-2.5 text-xs text-slate-600">
                    Resolution: {d.resolution_notes}
                  </p>
                )
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
