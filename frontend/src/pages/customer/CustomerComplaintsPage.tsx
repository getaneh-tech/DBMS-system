import { useState } from 'react';
import { LuMessageSquareWarning } from 'react-icons/lu';
import { useGetMyComplaintsQuery, useSubmitComplaintMutation } from '@/api/engagementApi';
import type { ComplaintCategory } from '@/types/engagement';

export function CustomerComplaintsPage() {
  const { data, isLoading } = useGetMyComplaintsQuery();
  const [submitComplaint, { isLoading: submitting }] = useSubmitComplaintMutation();

  const complaints = data?.data ?? [];
  const [category, setCategory] = useState<ComplaintCategory>('product_quality');
  const [subject, setSubject] = useState('');
  const [description, setDescription] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subject.trim() || !description.trim()) return;
    setFeedback(null);
    try {
      await submitComplaint({
        category,
        subject: subject.trim(),
        description: description.trim(),
      }).unwrap();
      setSubject('');
      setDescription('');
      setFeedback('Complaint submitted and logged for review.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to submit complaint.');
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Customer Complaints</h1>
        <p className="text-sm text-slate-500">
          Submit order, delivery, or product complaints and track resolution progress.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <LuMessageSquareWarning className="h-4 w-4 text-blue-600" />
          Submit a Complaint
        </h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value as ComplaintCategory)}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          >
            <option value="product_quality">Product Quality</option>
            <option value="delivery_issue">Delivery Issue</option>
            <option value="payment_issue">Payment Issue</option>
            <option value="seller_behavior">Seller Conduct</option>
            <option value="other">Other</option>
          </select>
          <input
            type="text"
            required
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="Complaint subject"
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
          />
        </div>
        <textarea
          rows={3}
          required
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe the issue..."
          className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={submitting}
          className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
        >
          {submitting ? 'Submitting...' : 'Submit Complaint'}
        </button>
      </form>

      <section className="space-y-3">
        <h2 className="text-base font-bold text-slate-900">My Complaints</h2>
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading complaints...</p>
        ) : complaints.length === 0 ? (
          <p className="text-sm text-slate-500">No complaints submitted yet.</p>
        ) : (
          complaints.map((c) => (
            <div key={c.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-slate-900">
                    {c.reference_number}
                  </span>
                  <span className="ml-2 text-sm font-semibold text-slate-900">{c.subject}</span>
                </div>
                <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-blue-700">
                  {c.status.replace(/_/g, ' ')}
                </span>
              </div>
              <p className="mt-1 text-sm text-slate-600">{c.description}</p>
              {c.seller_response && (
                <p className="mt-2 rounded bg-slate-50 p-2 text-xs text-slate-700">
                  <strong>Seller Response:</strong> {c.seller_response}
                </p>
              )}
              {c.resolution_notes && (
                <p className="mt-2 rounded bg-emerald-50 p-2 text-xs text-emerald-800">
                  <strong>Resolution:</strong> {c.resolution_notes}
                </p>
              )}
            </div>
          ))
        )}
      </section>
    </div>
  );
}
