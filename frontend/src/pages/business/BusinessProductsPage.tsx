import { useState, type ChangeEvent } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { LuArchive, LuGlobe, LuImagePlus, LuPencil, LuPlus, LuTrash2 } from 'react-icons/lu';
import { useGetCurrentBusinessProfileQuery } from '@/api/businessApi';
import {
  useArchiveTenantProductMutation,
  useCreateTenantProductMutation,
  useDeleteProductImageMutation,
  useListPublicCategoriesQuery,
  useListTenantProductsQuery,
  usePublishTenantProductMutation,
  useUpdateTenantProductMutation,
  useUploadProductImageMutation,
} from '@/api/marketplaceApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { usePermissions } from '@/hooks/usePermissions';
import { productFormSchema, type ProductFormValues } from '@/schemas/marketplace';
import type { TenantProduct } from '@/types/marketplace';
import { extractApiErrorMessage } from '@/utils/errors';

export function BusinessProductsPage() {
  const { can } = usePermissions();
  const canCreate = can('products.create', 'tenant');
  const canUpdate = can('products.update', 'tenant');
  const canPublish = can('products.publish', 'tenant');
  const canDelete = can('products.delete', 'tenant');

  const { data: bizRes } = useGetCurrentBusinessProfileQuery();
  const { data: catRes } = useListPublicCategoriesQuery();
  const { data: prodRes, isLoading } = useListTenantProductsQuery();

  const [createProduct, { isLoading: creating }] = useCreateTenantProductMutation();
  const [updateProduct, { isLoading: updating }] = useUpdateTenantProductMutation();
  const [publishProduct] = usePublishTenantProductMutation();
  const [archiveProduct] = useArchiveTenantProductMutation();
  const [uploadImage, { isLoading: uploadingImg }] = useUploadProductImageMutation();
  const [deleteImage] = useDeleteProductImageMutation();

  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<TenantProduct | null>(null);
  const [imageTarget, setImageTarget] = useState<TenantProduct | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const business = bizRes?.data;
  const categories = catRes?.data.results ?? [];
  const products = prodRes?.data.results ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ProductFormValues>({
    resolver: zodResolver(productFormSchema),
    defaultValues: {
      category: '',
      name: '',
      sku: '',
      description: '',
      price: 0,
      discounted_price: null,
      stock_quantity: 0,
      is_tracked: true,
      min_order_quantity: 1,
      is_visible: true,
    },
  });

  const openCreate = () => {
    setEditing(null);
    reset({
      category: categories[0]?.id ?? '',
      name: '',
      sku: '',
      description: '',
      price: 0,
      discounted_price: null,
      stock_quantity: 0,
      is_tracked: true,
      min_order_quantity: 1,
      is_visible: true,
    });
    setShowForm(true);
  };

  const openEdit = (prod: TenantProduct) => {
    setEditing(prod);
    reset({
      category: prod.category,
      name: prod.name,
      sku: prod.sku,
      description: prod.description,
      price: Number(prod.price),
      discounted_price: prod.discounted_price ? Number(prod.discounted_price) : null,
      stock_quantity: prod.stock_quantity,
      is_tracked: prod.is_tracked,
      min_order_quantity: prod.min_order_quantity,
      is_visible: prod.is_visible,
    });
    setShowForm(true);
  };

  const onSubmit = async (values: ProductFormValues) => {
    setFeedback(null);
    try {
      if (editing) {
        await updateProduct({ id: editing.id, body: values }).unwrap();
        setFeedback({ type: 'success', text: 'Product updated successfully.' });
      } else {
        await createProduct(values).unwrap();
        setFeedback({ type: 'success', text: 'Product created as draft.' });
      }
      setShowForm(false);
      setEditing(null);
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to save product.') });
    }
  };

  const handlePublishToggle = async (prod: TenantProduct) => {
    setFeedback(null);
    try {
      await publishProduct({ id: prod.id, publish: prod.status !== 'published' }).unwrap();
      setFeedback({
        type: 'success',
        text: prod.status === 'published' ? 'Product unpublished.' : 'Product published to marketplace.',
      });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Cannot change publish state.') });
    }
  };

  const handleArchive = async (id: string) => {
    setFeedback(null);
    try {
      await archiveProduct(id).unwrap();
      setFeedback({ type: 'success', text: 'Product archived.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Archive failed.') });
    }
  };

  const handleImageUpload = async () => {
    if (!imageTarget || !selectedFile) return;
    setFeedback(null);
    try {
      await uploadImage({
        productId: imageTarget.id,
        image: selectedFile,
        is_primary: imageTarget.images.length === 0,
      }).unwrap();
      setSelectedFile(null);
      setFeedback({ type: 'success', text: 'Product image uploaded.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Image upload failed.') });
    }
  };

  const handleImageDelete = async (imageId: string) => {
    setFeedback(null);
    try {
      await deleteImage(imageId).unwrap();
      setFeedback({ type: 'success', text: 'Product image removed.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Could not remove image.') });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Products</h1>
          <p className="text-xs text-muted-foreground">
            Manage your business product catalog, pricing, images, and marketplace visibility.
          </p>
        </div>
        {canCreate && (
          <Button size="sm" onClick={openCreate}>
            <LuPlus className="h-4 w-4" aria-hidden="true" />
            <span>Add Product</span>
          </Button>
        )}
      </div>

      {business && !business.is_marketplace_eligible && (
        <Alert variant="warning">
          Your business status is <strong>{business.verification_status}</strong>. You can prepare
          draft products, but publishing to the public marketplace requires platform approval.
        </Alert>
      )}

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      {showForm && (
        <Card className="p-6">
          <h2 className="mb-4 text-base font-semibold text-foreground">
            {editing ? `Edit: ${editing.name}` : 'Create Product'}
          </h2>
          <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <Input
                label="Product Name"
                placeholder="e.g., Wireless Earbuds"
                error={errors.name?.message}
                {...register('name')}
              />
              <div className="flex flex-col gap-1.5">
                <label htmlFor="prod-cat" className="text-sm font-medium text-foreground">
                  Category
                </label>
                <select
                  id="prod-cat"
                  className="h-10 rounded-lg border border-input bg-card px-3 text-sm text-foreground"
                  {...register('category')}
                >
                  <option value="">Select category...</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
                {errors.category && (
                  <p role="alert" className="text-xs font-medium text-error">
                    {errors.category.message}
                  </p>
                )}
              </div>
              <Input
                label="SKU (optional)"
                placeholder="SKU-001"
                error={errors.sku?.message}
                {...register('sku')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
              <Input
                label="Price (ETB)"
                type="number"
                step="0.01"
                error={errors.price?.message}
                {...register('price')}
              />
              <Input
                label="Discounted Price"
                type="number"
                step="0.01"
                error={errors.discounted_price?.message}
                {...register('discounted_price')}
              />
              <Input
                label="Stock Quantity"
                type="number"
                error={errors.stock_quantity?.message}
                {...register('stock_quantity')}
              />
              <Input
                label="Min Order Qty"
                type="number"
                error={errors.min_order_quantity?.message}
                {...register('min_order_quantity')}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="prod-desc" className="text-sm font-medium text-foreground">
                Description
              </label>
              <textarea
                id="prod-desc"
                rows={3}
                className="w-full rounded-lg border border-input bg-card px-3 py-2 text-sm text-foreground"
                {...register('description')}
              />
            </div>

            <div className="flex flex-wrap gap-4 text-sm text-foreground">
              <label className="inline-flex items-center gap-2">
                <input type="checkbox" {...register('is_tracked')} />
                <span>Track stock quantity</span>
              </label>
              <label className="inline-flex items-center gap-2">
                <input type="checkbox" {...register('is_visible')} />
                <span>Visible when published</span>
              </label>
            </div>

            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setShowForm(false);
                  setEditing(null);
                }}
              >
                Cancel
              </Button>
              <Button type="submit" isLoading={creating || updating}>
                {editing ? 'Save Changes' : 'Save Draft'}
              </Button>
            </div>
          </form>
        </Card>
      )}

      {imageTarget && (
        <Card className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-foreground">
              Images — {imageTarget.name}
            </h2>
            <Button size="sm" variant="ghost" onClick={() => setImageTarget(null)}>
              Close
            </Button>
          </div>
          {canUpdate && (
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <input
                type="file"
                accept=".jpg,.jpeg,.png,.webp"
                onChange={(e: ChangeEvent<HTMLInputElement>) =>
                  setSelectedFile(e.target.files?.[0] ?? null)
                }
                className="text-xs text-muted-foreground"
              />
              <Button
                size="sm"
                disabled={!selectedFile}
                isLoading={uploadingImg}
                onClick={handleImageUpload}
              >
                Upload Image
              </Button>
            </div>
          )}
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {imageTarget.images.map((img) => (
              <div key={img.id} className="relative overflow-hidden rounded-lg border border-border p-2">
                {img.image_url && (
                  <img
                    src={img.image_url}
                    alt={img.alt_text || imageTarget.name}
                    className="h-28 w-full rounded object-cover"
                  />
                )}
                <div className="mt-2 flex items-center justify-between text-xs">
                  <span>{img.is_primary ? 'Primary' : 'Gallery'}</span>
                  {canUpdate && (
                    <button
                      type="button"
                      onClick={() => handleImageDelete(img.id)}
                      className="text-error hover:underline"
                      aria-label="Delete image"
                    >
                      <LuTrash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground">
              <tr>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Price</th>
                <th className="px-4 py-3">Stock</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-xs text-muted-foreground">
                    Loading products...
                  </td>
                </tr>
              ) : products.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-xs text-muted-foreground">
                    No products created yet. Click &ldquo;Add Product&rdquo; to create your first
                    item.
                  </td>
                </tr>
              ) : (
                products.map((prod) => (
                  <tr key={prod.id} className="hover:bg-muted/30">
                    <td className="px-4 py-3">
                      <p className="font-medium text-foreground">{prod.name}</p>
                      <p className="font-mono text-xs text-muted-foreground">{prod.sku || 'No SKU'}</p>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">{prod.category_name}</td>
                    <td className="px-4 py-3 font-medium text-foreground">
                      {prod.currency} {prod.effective_price}
                      {prod.discounted_price && (
                        <span className="ml-1.5 text-xs text-muted-foreground line-through">
                          {prod.price}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {prod.is_tracked ? prod.stock_quantity : 'Made to order'}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={prod.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex justify-end gap-1.5">
                        {canUpdate && (
                          <>
                            <Button size="sm" variant="ghost" onClick={() => openEdit(prod)} aria-label="Edit product">
                              <LuPencil className="h-4 w-4" aria-hidden="true" />
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => setImageTarget(prod)}
                              aria-label="Manage images"
                            >
                              <LuImagePlus className="h-4 w-4" aria-hidden="true" />
                            </Button>
                          </>
                        )}
                        {canPublish && prod.status !== 'archived' && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handlePublishToggle(prod)}
                          >
                            <LuGlobe className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>{prod.status === 'published' ? 'Unpublish' : 'Publish'}</span>
                          </Button>
                        )}
                        {canDelete && prod.status !== 'archived' && (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => handleArchive(prod.id)}
                            aria-label="Archive product"
                          >
                            <LuArchive className="h-4 w-4" aria-hidden="true" />
                          </Button>
                        )}
                      </div>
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
