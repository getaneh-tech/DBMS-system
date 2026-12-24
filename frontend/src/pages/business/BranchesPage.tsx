import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { LuMapPin, LuPlus } from 'react-icons/lu';
import {
  useCreateBranchMutation,
  useListBranchesQuery,
  useUpdateBranchMutation,
} from '@/api/businessApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { usePermissions } from '@/hooks/usePermissions';
import { branchSchema, type BranchFormValues } from '@/schemas/business';
import { extractApiErrorMessage } from '@/utils/errors';

export function BranchesPage() {
  const { can } = usePermissions();
  const canManage = can('branches.manage', 'tenant');
  const { data, isLoading } = useListBranchesQuery();
  const [createBranch, { isLoading: creating }] = useCreateBranchMutation();
  const [updateBranch] = useUpdateBranchMutation();
  const [showForm, setShowForm] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const branches = data?.data.results ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<BranchFormValues>({
    resolver: zodResolver(branchSchema),
    defaultValues: {
      name: '',
      code: '',
      phone_number: '',
      email: '',
      region: 'Addis Ababa',
      city: 'Addis Ababa',
      address_line: '',
      is_primary: false,
      is_active: true,
    },
  });

  const onCreate = async (values: BranchFormValues) => {
    setFeedback(null);
    try {
      await createBranch(values).unwrap();
      reset();
      setShowForm(false);
      setFeedback({ type: 'success', text: 'Branch created successfully.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to create branch.') });
    }
  };

  const toggleActive = async (id: string, currentActive: boolean) => {
    setFeedback(null);
    try {
      await updateBranch({ id, body: { is_active: !currentActive } }).unwrap();
      setFeedback({ type: 'success', text: 'Branch status updated.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Update failed.') });
    }
  };

  const makePrimary = async (id: string) => {
    setFeedback(null);
    try {
      await updateBranch({ id, body: { is_primary: true } }).unwrap();
      setFeedback({ type: 'success', text: 'Primary branch updated.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Update failed.') });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Branches</h1>
          <p className="text-xs text-muted-foreground">
            Manage stores, warehouses, and pickup locations for this business tenant.
          </p>
        </div>
        {canManage && (
          <Button size="sm" onClick={() => setShowForm((v) => !v)}>
            <LuPlus className="h-4 w-4" aria-hidden="true" />
            <span>{showForm ? 'Close Form' : 'Add Branch'}</span>
          </Button>
        )}
      </div>

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      {showForm && canManage && (
        <Card className="p-6">
          <h2 className="mb-4 text-base font-semibold text-foreground">New Branch</h2>
          <form onSubmit={handleSubmit(onCreate)} noValidate className="space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Branch Name"
                placeholder="Bole Branch"
                error={errors.name?.message}
                {...register('name')}
              />
              <Input
                label="Branch Code"
                placeholder="BOLE-01"
                error={errors.code?.message}
                {...register('code')}
              />
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Phone Number"
                placeholder="+251911000000"
                error={errors.phone_number?.message}
                {...register('phone_number')}
              />
              <Input
                label="Branch Email"
                type="email"
                placeholder="bole@business.et"
                error={errors.email?.message}
                {...register('email')}
              />
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <Input label="Region" {...register('region')} />
              <Input label="City" {...register('city')} />
              <Input label="Address" {...register('address_line')} />
            </div>
            <label className="inline-flex items-center gap-2 text-sm text-foreground">
              <input type="checkbox" {...register('is_primary')} />
              <span>Set as primary branch</span>
            </label>
            <div className="flex justify-end gap-2">
              <Button variant="outline" type="button" onClick={() => setShowForm(false)}>
                Cancel
              </Button>
              <Button type="submit" isLoading={creating}>
                Create Branch
              </Button>
            </div>
          </form>
        </Card>
      )}

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading branches...</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {branches.map((branch) => (
            <Card key={branch.id} className="flex flex-col justify-between p-5">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-base font-semibold text-foreground">{branch.name}</h3>
                    <p className="font-mono text-xs text-muted-foreground">{branch.code}</p>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <StatusBadge status={branch.is_active ? 'active' : 'suspended'} />
                    {branch.is_primary && (
                      <span className="rounded-full bg-accent px-2 py-0.5 text-[10px] font-semibold text-primary">
                        Primary
                      </span>
                    )}
                  </div>
                </div>
                <p className="mt-3 flex items-start gap-1.5 text-xs text-muted-foreground">
                  <LuMapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
                  <span>
                    {[branch.address_line, branch.city, branch.region].filter(Boolean).join(', ') ||
                      'Address not set'}
                  </span>
                </p>
              </div>

              {canManage && (
                <div className="mt-4 flex flex-wrap gap-2 border-t border-border pt-3">
                  {!branch.is_primary && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => makePrimary(branch.id)}
                    >
                      Set Primary
                    </Button>
                  )}
                  {!branch.is_primary && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => toggleActive(branch.id, branch.is_active)}
                    >
                      {branch.is_active ? 'Deactivate' : 'Activate'}
                    </Button>
                  )}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
