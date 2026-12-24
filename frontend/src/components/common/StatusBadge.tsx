import type { VerificationStatus } from '@/types/business';

const STATUS_META: Record<string, { label: string; className: string }> = {
  draft: { label: 'Draft', className: 'border-border bg-muted text-muted-foreground' },
  submitted: { label: 'Submitted', className: 'border-info/30 bg-info/10 text-info' },
  under_review: { label: 'Under Review', className: 'border-primary/30 bg-accent text-primary' },
  more_info_required: {
    label: 'More Info Required',
    className: 'border-warning/30 bg-warning/15 text-warning',
  },
  approved: { label: 'Approved', className: 'border-success/30 bg-success/10 text-success' },
  rejected: { label: 'Rejected', className: 'border-error/30 bg-error/10 text-error' },
  suspended: { label: 'Suspended', className: 'border-error/30 bg-error/10 text-error' },
  pending: { label: 'Pending', className: 'border-warning/30 bg-warning/15 text-warning' },
  verified: { label: 'Verified', className: 'border-success/30 bg-success/10 text-success' },
  accepted: { label: 'Accepted', className: 'border-success/30 bg-success/10 text-success' },
  revoked: { label: 'Revoked', className: 'border-error/30 bg-error/10 text-error' },
  expired: { label: 'Expired', className: 'border-border bg-muted text-muted-foreground' },
  active: { label: 'Active', className: 'border-success/30 bg-success/10 text-success' },
};

interface StatusBadgeProps {
  status: VerificationStatus | string;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const meta = STATUS_META[status] ?? {
    label: status.replace(/_/g, ' '),
    className: 'border-border bg-muted text-foreground',
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${meta.className}`}
    >
      {meta.label}
    </span>
  );
}
