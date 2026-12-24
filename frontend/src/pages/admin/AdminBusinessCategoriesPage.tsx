import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { LuPlus } from 'react-icons/lu';
import {
  useCreateBusinessCategoryMutation,
  useListBusinessCategoriesQuery,
  useUpdateBusinessCategoryMutation,
} from '@/api/businessApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { usePermissions } from '@/hooks/usePermissions';
import {
  businessCategorySchema,
  type BusinessCategoryFormValues,
} from '@/schemas/business';
import { extractApiErrorMessage } from '@/utils/errors';

export function AdminBusinessCategoriesPage() {
  const { can } = usePermissions();
  const canManage = can('business_categories.manage', 'platform');
  const { data, isLoading } = useListBusinessCategoriesQuery();
  const [createCategory, { isLoading: creating }] = useCreateBusinessCategoryMutation();
  const [updateCategory] = useUpdateBusinessCategoryMutation();
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const categories = data?.data.results ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<BusinessCategoryFormValues>({
    resolver: zodResolver(businessCategorySchema),
    defaultValues: { name: '', description: '', is_active: true },
  });

  const onCreate = async (values: BusinessCategoryFormValues) => {
    setFeedback(null);
    try {
      await createCategory(values).unwrap();
      reset();
      setFeedback({ type: 'success', text: 'Business category created.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to create category.') });
    }
  };

  const toggleActive = async (id: string, isActive: boolean) => {
    setFeedback(null);
    try {
      await updateCategory({ id, body: { is_active: !isActive } }).unwrap();
      setFeedback({ type: 'success', text: 'Category updated.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Update failed.') });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-primary">Business Categories</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Configure business classification categories used during onboarding and verification.
        </p>
      </div>

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      {canManage && (
        <Card className="p-5">
          <form onSubmit={handleSubmit(onCreate)} className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <Input
              label="Category Name"
              placeholder="e.g., Agriculture & Export"
              error={errors.name?.message}
              {...register('name')}
            />
            <Input
              label="Description"
              placeholder="Short description..."
              error={errors.description?.message}
              {...register('description')}
            />
            <div className="flex items-end">
              <Button type="submit" className="w-full" isLoading={creating}>
                <LuPlus className="h-4 w-4" aria-hidden="true" />
                <span>Add Category</span>
              </Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[540px] text-left text-sm">
            <thead className="bg-accent text-xs font-semibold text-accent-foreground">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Slug</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {isLoading ? (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-xs text-muted-foreground">
                    Loading categories...
                  </td>
                </tr>
              ) : (
                categories.map((cat) => (
                  <tr key={cat.id}>
                    <td className="px-4 py-3">
                      <p className="font-medium text-foreground">{cat.name}</p>
                      <p className="text-xs text-muted-foreground">{cat.description}</p>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-muted-foreground">{cat.slug}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={cat.is_active ? 'active' : 'suspended'} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      {canManage && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => toggleActive(cat.id, cat.is_active)}
                        >
                          {cat.is_active ? 'Disable' : 'Enable'}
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
