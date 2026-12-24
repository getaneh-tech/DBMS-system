import { useState } from 'react';
import { LuDownload, LuEye, LuSearch } from 'react-icons/lu';
import {
  useGetAdminBusinessDetailQuery,
  useListAdminBusinessesQuery,
  useReviewBusinessDocumentMutation,
  useReviewBusinessStatusMutation,
} from '@/api/businessApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { APP_URLS } from '@/config/appUrls';
import { usePermissions } from '@/hooks/usePermissions';
import type { VerificationStatus } from '@/types/business';
import { extractApiErrorMessage } from '@/utils/errors';

const STATUS_FILTERS: Array<{ value: string; label: string }> = [
  { value: '', label: 'All Statuses' },
  { value: 'submitted', label: 'Submitted' },
  { value: 'under_review', label: 'Under Review' },
  { value: 'more_info_required', label: 'More Info Required' },
  { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' },
  { value: 'suspended', label: 'Suspended' },
];

export function AdminBusinessesPage() {
  const { can } = usePermissions();
  const canApprove = can('businesses.approve', 'platform');
  const canSuspend = can('businesses.suspend', 'platform');

  const [statusFilter, setStatusFilter] = useState('');
  const [search, setSearch] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [notes, setNotes] = useState('');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const { data: listRes, isLoading } = useListAdminBusinessesQuery({
    verification_status: statusFilter || undefined,
    search: search.trim() || undefined,
  });
  const { data: detailRes, isFetching: loadingDetail } = useGetAdminBusinessDetailQuery(
    selectedId ?? '',
    { skip: !selectedId },
  );

  const [reviewStatus, { isLoading: reviewing }] = useReviewBusinessStatusMutation();
  const [reviewDoc] = useReviewBusinessDocumentMutation();

  const businesses = listRes?.data.results ?? [];
  const detail = detailRes?.data;

  const handleTransition = async (id: string, target: VerificationStatus) => {
    setFeedback(null);
    try {
      await reviewStatus({ id, status: target, notes }).unwrap();
      setNotes('');
      setFeedback({ type: 'success', text: `Business status updated to ${target.replace(/_/g, ' ')}.` });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Transition failed.') });
    }
  };

  const handleDocReview = async (docId: string, status: 'verified' | 'rejected') => {
    setFeedback(null);
    try {
      await reviewDoc({ id: docId, status }).unwrap();
      setFeedback({ type: 'success', text: `Document marked as ${status}.` });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Document review failed.') });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-primary">Business Verification Queue</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Review registrations, verify evidence documents, and approve, reject, or suspend tenants.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <LuSearch
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search business or owner..."
              className="h-9 rounded-lg border border-input bg-card pl-9 pr-3 text-sm text-foreground"
            />
          </div>
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-9 rounded-lg border border-input bg-card px-3 text-sm text-foreground"
          >
            {STATUS_FILTERS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-5">
        <Card className="overflow-hidden xl:col-span-3">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[600px] text-left text-sm">
              <thead className="bg-accent text-xs font-semibold text-accent-foreground">
                <tr>
                  <th className="px-4 py-3">Business</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Owner</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border bg-card">
                {isLoading ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-xs text-muted-foreground">
                      Loading business applications...
                    </td>
                  </tr>
                ) : businesses.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-xs text-muted-foreground">
                      No business applications match the current filter.
                    </td>
                  </tr>
                ) : (
                  businesses.map((biz) => (
                    <tr
                      key={biz.id}
                      className={`hover:bg-muted/40 ${selectedId === biz.id ? 'bg-accent/40' : ''}`}
                    >
                      <td className="px-4 py-3">
                        <p className="font-semibold text-foreground">{biz.display_name}</p>
                        <p className="text-xs text-muted-foreground">{biz.legal_name}</p>
                      </td>
                      <td className="px-4 py-3 text-xs text-muted-foreground">{biz.category_name}</td>
                      <td className="px-4 py-3 text-xs text-muted-foreground">{biz.owner_email}</td>
                      <td className="px-4 py-3">
                        <StatusBadge status={biz.verification_status} />
                      </td>
                      <td className="px-4 py-3 text-right">
                        <Button size="sm" variant="outline" onClick={() => setSelectedId(biz.id)}>
                          <LuEye className="h-4 w-4" aria-hidden="true" />
                          <span>Review</span>
                        </Button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="p-5 xl:col-span-2">
          {!selectedId ? (
            <div className="flex h-64 flex-col items-center justify-center text-center text-sm text-muted-foreground">
              Select a business application from the queue to inspect documents and take action.
            </div>
          ) : loadingDetail || !detail ? (
            <p className="text-sm text-muted-foreground">Loading application details...</p>
          ) : (
            <div className="space-y-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-lg font-bold text-foreground">
                    {detail.business.display_name}
                  </h2>
                  <p className="text-xs text-muted-foreground">{detail.business.legal_name}</p>
                </div>
                <StatusBadge status={detail.business.verification_status} />
              </div>

              <dl className="grid grid-cols-2 gap-x-3 gap-y-2 rounded-lg border border-border bg-muted/30 p-3 text-xs">
                <div>
                  <dt className="text-muted-foreground">Owner</dt>
                  <dd className="font-medium text-foreground">{detail.business.owner_email}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Phone</dt>
                  <dd className="font-medium text-foreground">{detail.business.contact_phone}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">License / Reg No.</dt>
                  <dd className="font-medium text-foreground">
                    {detail.business.registration_number || '—'}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">TIN / Tax ID</dt>
                  <dd className="font-medium text-foreground">{detail.business.tax_id || '—'}</dd>
                </div>
              </dl>

              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Verification Documents ({detail.documents.length})
                </h3>
                {detail.documents.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No documents uploaded.</p>
                ) : (
                  <ul className="space-y-2">
                    {detail.documents.map((doc) => (
                      <li
                        key={doc.id}
                        className="flex items-center justify-between gap-2 rounded-lg border border-border p-2.5 text-xs"
                      >
                        <div className="min-w-0">
                          <p className="truncate font-medium text-foreground">
                            {doc.original_filename}
                          </p>
                          <p className="capitalize text-muted-foreground">
                            {doc.document_type.replace(/_/g, ' ')}
                          </p>
                        </div>
                        <div className="flex shrink-0 items-center gap-1.5">
                          <StatusBadge status={doc.status} />
                          <a
                            href={`${APP_URLS.apiBaseUrl}/businesses/documents/${doc.id}/download/`}
                            className="rounded p-1 text-primary hover:bg-accent"
                            aria-label={`Download ${doc.original_filename}`}
                          >
                            <LuDownload className="h-4 w-4" aria-hidden="true" />
                          </a>
                          {canApprove && doc.status === 'pending' && (
                            <>
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => handleDocReview(doc.id, 'verified')}
                              >
                                Verify
                              </Button>
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => handleDocReview(doc.id, 'rejected')}
                              >
                                Reject
                              </Button>
                            </>
                          )}
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="space-y-2 border-t border-border pt-4">
                <label htmlFor="review-notes" className="text-xs font-semibold text-foreground">
                  Decision Notes (required for reject / more info / suspend)
                </label>
                <textarea
                  id="review-notes"
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Enter review notes..."
                  className="w-full rounded-lg border border-input bg-card px-3 py-2 text-xs text-foreground"
                />
                <div className="flex flex-wrap gap-2">
                  {detail.business.verification_status === 'submitted' && (
                    <Button
                      size="sm"
                      variant="outline"
                      isLoading={reviewing}
                      onClick={() => handleTransition(detail.business.id, 'under_review')}
                    >
                      Start Review
                    </Button>
                  )}
                  {canApprove &&
                    ['submitted', 'under_review'].includes(detail.business.verification_status) && (
                      <>
                        <Button
                          size="sm"
                          isLoading={reviewing}
                          onClick={() => handleTransition(detail.business.id, 'approved')}
                        >
                          Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          isLoading={reviewing}
                          onClick={() => handleTransition(detail.business.id, 'more_info_required')}
                        >
                          Request Info
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          isLoading={reviewing}
                          onClick={() => handleTransition(detail.business.id, 'rejected')}
                        >
                          Reject
                        </Button>
                      </>
                    )}
                  {canSuspend && detail.business.verification_status === 'approved' && (
                    <Button
                      size="sm"
                      variant="destructive"
                      isLoading={reviewing}
                      onClick={() => handleTransition(detail.business.id, 'suspended')}
                    >
                      Suspend
                    </Button>
                  )}
                  {canSuspend && detail.business.verification_status === 'suspended' && (
                    <Button
                      size="sm"
                      isLoading={reviewing}
                      onClick={() => handleTransition(detail.business.id, 'approved')}
                    >
                      Reactivate
                    </Button>
                  )}
                </div>
              </div>

              <div className="border-t border-border pt-4">
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Status History
                </h3>
                <ul className="space-y-2">
                  {detail.history.map((h) => (
                    <li key={h.id} className="border-l-2 border-primary/40 pl-2.5 text-xs">
                      <div className="flex items-center gap-2">
                        <StatusBadge status={h.to_status} />
                        <span className="text-[11px] text-muted-foreground">{h.actor_email}</span>
                      </div>
                      {h.notes && <p className="mt-0.5 text-muted-foreground">{h.notes}</p>}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
