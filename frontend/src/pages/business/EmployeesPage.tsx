import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { LuMailPlus, LuUserX } from 'react-icons/lu';
import { useListBranchesQuery } from '@/api/businessApi';
import {
  useCreateInvitationMutation,
  useListEmployeesQuery,
  useListInvitationsQuery,
  useListTenantRolesQuery,
  useRevokeInvitationMutation,
  useUpdateEmployeeStatusMutation,
} from '@/api/employeeApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useAuth } from '@/hooks/useAuth';
import { usePermissions } from '@/hooks/usePermissions';
import { inviteEmployeeSchema, type InviteEmployeeFormValues } from '@/schemas/business';
import { extractApiErrorMessage } from '@/utils/errors';

export function EmployeesPage() {
  const { user } = useAuth();
  const { can } = usePermissions();
  const canInvite = can('employees.invite', 'tenant');
  const canSuspend = can('employees.suspend', 'tenant');

  const { data: empRes, isLoading } = useListEmployeesQuery();
  const { data: invRes } = useListInvitationsQuery();
  const { data: roleRes } = useListTenantRolesQuery();
  const { data: branchRes } = useListBranchesQuery();

  const [createInvitation, { isLoading: inviting }] = useCreateInvitationMutation();
  const [revokeInvitation] = useRevokeInvitationMutation();
  const [updateStatus] = useUpdateEmployeeStatusMutation();

  const [showInvite, setShowInvite] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const employees = empRes?.data.results ?? [];
  const invitations = invRes?.data.results ?? [];
  const roles = roleRes?.data.results ?? [];
  const branches = branchRes?.data.results ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<InviteEmployeeFormValues>({
    resolver: zodResolver(inviteEmployeeSchema),
    defaultValues: { email: '', role: '', branch: '' },
  });

  const onInvite = async (values: InviteEmployeeFormValues) => {
    setFeedback(null);
    try {
      await createInvitation({
        email: values.email,
        role: values.role,
        branch: values.branch || null,
      }).unwrap();
      reset();
      setShowInvite(false);
      setFeedback({ type: 'success', text: 'Invitation sent successfully.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to invite employee.') });
    }
  };

  const handleStatusChange = async (id: string, nextStatus: 'active' | 'suspended' | 'revoked') => {
    setFeedback(null);
    try {
      await updateStatus({ id, status: nextStatus }).unwrap();
      setFeedback({ type: 'success', text: `Employee membership set to ${nextStatus}.` });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Status change failed.') });
    }
  };

  const handleRevokeInvite = async (id: string) => {
    setFeedback(null);
    try {
      await revokeInvitation(id).unwrap();
      setFeedback({ type: 'success', text: 'Invitation revoked.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to revoke invite.') });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Employees &amp; Roles</h1>
          <p className="text-xs text-muted-foreground">
            Invite staff, assign tenant-scoped roles and branches, and control active access.
          </p>
        </div>
        {canInvite && (
          <Button size="sm" onClick={() => setShowInvite((v) => !v)}>
            <LuMailPlus className="h-4 w-4" aria-hidden="true" />
            <span>{showInvite ? 'Close' : 'Invite Employee'}</span>
          </Button>
        )}
      </div>

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      {showInvite && canInvite && (
        <Card className="p-6">
          <h2 className="mb-4 text-base font-semibold text-foreground">Send Employee Invitation</h2>
          <form onSubmit={handleSubmit(onInvite)} noValidate className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <Input
              label="Email Address"
              type="email"
              placeholder="staff@business.et"
              error={errors.email?.message}
              {...register('email')}
            />
            <div className="flex flex-col gap-1.5">
              <label htmlFor="invite-role" className="text-sm font-medium text-foreground">
                Role
              </label>
              <select
                id="invite-role"
                className="h-10 rounded-lg border border-input bg-card px-3 text-sm text-foreground"
                {...register('role')}
              >
                <option value="">Select role...</option>
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
              {errors.role && (
                <p role="alert" className="text-xs font-medium text-error">
                  {errors.role.message}
                </p>
              )}
            </div>
            <div className="flex flex-col gap-1.5">
              <label htmlFor="invite-branch" className="text-sm font-medium text-foreground">
                Branch (optional)
              </label>
              <select
                id="invite-branch"
                className="h-10 rounded-lg border border-input bg-card px-3 text-sm text-foreground"
                {...register('branch')}
              >
                <option value="">All / unassigned</option>
                {branches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name} ({b.code})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-end">
              <Button type="submit" className="w-full" isLoading={inviting}>
                Send Invite
              </Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="overflow-hidden">
        <div className="border-b border-border px-5 py-3.5">
          <h2 className="text-sm font-semibold text-foreground">
            Team Members ({employees.length})
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground">
              <tr>
                <th className="px-5 py-3">Employee</th>
                <th className="px-5 py-3">Roles</th>
                <th className="px-5 py-3">Primary Branch</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {isLoading ? (
                <tr>
                  <td colSpan={5} className="px-5 py-6 text-center text-xs text-muted-foreground">
                    Loading team members...
                  </td>
                </tr>
              ) : (
                employees.map((emp) => (
                  <tr key={emp.id} className="hover:bg-muted/30">
                    <td className="px-5 py-3">
                      <p className="font-medium text-foreground">{emp.full_name || emp.email}</p>
                      <p className="text-xs text-muted-foreground">{emp.email}</p>
                    </td>
                    <td className="px-5 py-3">
                      <div className="flex flex-wrap gap-1">
                        {emp.roles.map((r) => (
                          <span
                            key={r.id}
                            className="rounded-md bg-accent px-2 py-0.5 text-[11px] font-medium text-primary"
                          >
                            {r.name}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-5 py-3 text-xs text-muted-foreground">
                      {emp.primary_branch_name || 'Unassigned'}
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={emp.status} />
                    </td>
                    <td className="px-5 py-3 text-right">
                      {canSuspend && emp.user_id !== user?.id && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            handleStatusChange(
                              emp.id,
                              emp.status === 'active' ? 'suspended' : 'active',
                            )
                          }
                        >
                          {emp.status === 'active' ? 'Suspend' : 'Reactivate'}
                        </Button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <Card className="overflow-hidden">
        <div className="border-b border-border px-5 py-3.5">
          <h2 className="text-sm font-semibold text-foreground">
            Pending &amp; Past Invitations ({invitations.length})
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] text-left text-sm">
            <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground">
              <tr>
                <th className="px-5 py-3">Email</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Branch</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {invitations.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-6 text-center text-xs text-muted-foreground">
                    No invitations sent yet.
                  </td>
                </tr>
              ) : (
                invitations.map((inv) => (
                  <tr key={inv.id}>
                    <td className="px-5 py-3 font-medium text-foreground">{inv.email}</td>
                    <td className="px-5 py-3 text-xs text-muted-foreground">{inv.role_name}</td>
                    <td className="px-5 py-3 text-xs text-muted-foreground">
                      {inv.branch_name || '—'}
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={inv.status} />
                    </td>
                    <td className="px-5 py-3 text-right">
                      {canInvite && inv.status === 'pending' && (
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => handleRevokeInvite(inv.id)}
                        >
                          <LuUserX className="h-4 w-4" aria-hidden="true" />
                          <span>Revoke</span>
                        </Button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
