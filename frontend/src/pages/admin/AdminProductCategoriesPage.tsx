import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { LuPlus } from 'react-icons/lu';
import {
  useCreateProductCategoryMutation,
  useListAdminProductCategoriesQuery,
  useUpdateProductCategoryMutation,
} from '@/api/marketplaceApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { usePermissions } from '@/hooks/usePermissions';
import {
  productCategorySchema,
  type ProductCategoryFormValues,
} from '@/schemas/marketplace';
import { extractApiErrorMessage } from '@/utils/errors';

export function AdminProductCategoriesPage() {
  const { can } = usePermissions();
  const canManage = can('product_categories.manage', 'platform');
  const { data, isLoading } = useListAdminProductCategoriesQuery();
  const [createCategory, { isLoading: creating }] = useCreateProductCategoryMutation();
  const [updateCategory] = useUpdateProductCategoryMutation();
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const categories = data?.data.results ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ProductCategoryFormValues>({
    resolver: zodResolver(productCategorySchema),
    defaultValues: {
      name: '',
      parent: '',
      description: '',
      sort_order: 0,
      is_active: true,
      is_visible: true,
    },
  });

  const onCreate = async (values: ProductCategoryFormValues) => {
    setFeedback(null);
    try {
      await createCategory(values).unwrap();
      reset();
      setFeedback({ type: 'success', text: 'Product category created.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to create category.') });
    }
  };

  const toggleFlag = async (id: string, field: 'is_active' | 'is_visible', current: boolean) => {
    setFeedback(null);
    try {
      await updateCategory({ id, body: { [field]: !current } }).unwrap();
      setFeedback({ type: 'success', text: 'Product category updated.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Update failed.') });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-primary">Product Categories</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Manage hierarchical marketplace product categories (distinct from business categories).
        </p>
      </div>

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      {canManage && (
        <Card className="p-5">
          <form onSubmit={handleSubmit(onCreate)} className="grid grid-cols-1 gap-4 md:grid-cols-5">
            <Input
              label="Category Name"
              placeholder="e.g., Smartphones"
              error={errors.name?.message}
              {...register('name')}
            />
            <div className="flex flex-col gap-1.5">
              <label htmlFor="pcat-parent" className="text-sm font-medium text-foreground">
                Parent Category
              </label>
              <select
                id="pcat-parent"
                className="h-10 rounded-lg border border-input bg-card px-3 text-sm text-foreground"
                {...register('parent')}
              >
                <option value="">Top-level category</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>
            <Input
              label="Description"
              placeholder="Short description"
              error={errors.description?.message}
              {...register('description')}
            />
            <Input
              label="Sort Order"
              type="number"
              error={errors.sort_order?.message}
              {...register('sort_order')}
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
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="bg-accent text-xs font-semibold text-accent-foreground">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Parent</th>
                <th className="px-4 py-3">Order</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Visibility</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-xs text-muted-foreground">
                    Loading product categories...
                  </td>
                </tr>
              ) : (
                categories.map((cat) => (
                  <tr key={cat.id}>
                    <td className="px-4 py-3">
                      <p className="font-medium text-foreground">{cat.name}</p>
                      <p className="font-mono text-xs text-muted-foreground">{cat.slug}</p>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {cat.parent_name || '—'}
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">{cat.sort_order}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={cat.is_active ? 'active' : 'suspended'} />
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {cat.is_visible ? 'Visible' : 'Hidden'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {canManage && (
                        <div className="flex justify-end gap-2">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => toggleFlag(cat.id, 'is_active', cat.is_active)}
                          >
                            {cat.is_active ? 'Deactivate' : 'Activate'}
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => toggleFlag(cat.id, 'is_visible', cat.is_visible)}
                          >
                            {cat.is_visible ? 'Hide' : 'Show'}
                          </Button>
                        </div>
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
