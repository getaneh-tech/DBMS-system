import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useNavigate } from 'react-router-dom';
import { LuBriefcase } from 'react-icons/lu';
import { useGetCurrentSessionQuery } from '@/api/authApi';
import { useListBusinessCategoriesQuery, useRegisterBusinessMutation } from '@/api/businessApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useAppDispatch } from '@/hooks/storeHooks';
import {
  businessRegisterSchema,
  type BusinessRegisterFormValues,
} from '@/schemas/business';
import { setActiveTenantId, setSession } from '@/store/authSlice';
import { extractApiErrorMessage } from '@/utils/errors';

export function BusinessRegisterPage() {
  const [serverError, setServerError] = useState<string | null>(null);
  const { data: catData, isLoading: catsLoading } = useListBusinessCategoriesQuery();
  const [registerBusiness, { isLoading }] = useRegisterBusinessMutation();
  const { refetch: refetchSession } = useGetCurrentSessionQuery();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  const categories = catData?.data.results ?? [];

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<BusinessRegisterFormValues>({
    resolver: zodResolver(businessRegisterSchema),
    defaultValues: {
      category: '',
      legal_name: '',
      display_name: '',
      business_type: 'sole_proprietorship',
      registration_number: '',
      tax_id: '',
      contact_email: '',
      contact_phone: '',
      website: '',
      region: 'Addis Ababa',
      city: 'Addis Ababa',
      address_line: '',
      description: '',
      return_policy: '',
      submit_now: true,
    },
  });

  const onSubmit = async (values: BusinessRegisterFormValues) => {
    setServerError(null);
    try {
      const resp = await registerBusiness(values).unwrap();
      dispatch(setActiveTenantId(resp.data.tenant_id));
      const sessionRes = await refetchSession();
      if (sessionRes.data?.data) {
        dispatch(setSession(sessionRes.data.data));
        dispatch(setActiveTenantId(resp.data.tenant_id));
      }
      navigate('/settings', { replace: true });
    } catch (error) {
      setServerError(extractApiErrorMessage(error, 'Could not register your business.'));
    }
  };

  return (
    <div className="min-h-screen bg-background px-4 py-10">
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="text-center">
          <span className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
            <LuBriefcase className="h-6 w-6" aria-hidden="true" />
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
            Register Your Business
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Create your tenant-isolated DBMS workspace and submit your business for verification.
          </p>
        </div>

        <Card className="p-6 sm:p-8">
          {serverError && (
            <Alert variant="error" className="mb-5">
              {serverError}
            </Alert>
          )}

          <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Legal Business Name"
                placeholder="e.g., Addis Electronics PLC"
                error={errors.legal_name?.message}
                {...register('legal_name')}
              />
              <Input
                label="Store / Display Name"
                placeholder="e.g., Addis Electronics"
                error={errors.display_name?.message}
                {...register('display_name')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="category" className="text-sm font-medium text-foreground">
                  Business Category
                </label>
                <select
                  id="category"
                  disabled={catsLoading}
                  className="h-10 w-full rounded-lg border border-input bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  {...register('category')}
                >
                  <option value="">Select a category...</option>
                  {categories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name}
                    </option>
                  ))}
                </select>
                {errors.category && (
                  <p role="alert" className="text-xs font-medium text-error">
                    {errors.category.message}
                  </p>
                )}
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor="business_type" className="text-sm font-medium text-foreground">
                  Business Type
                </label>
                <select
                  id="business_type"
                  className="h-10 w-full rounded-lg border border-input bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  {...register('business_type')}
                >
                  <option value="sole_proprietorship">Sole Proprietorship</option>
                  <option value="plc">Private Limited Company (PLC)</option>
                  <option value="partnership">Partnership</option>
                  <option value="share_company">Share Company</option>
                  <option value="cooperative">Cooperative</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Registration / License No."
                placeholder="Optional during draft"
                error={errors.registration_number?.message}
                {...register('registration_number')}
              />
              <Input
                label="TIN / Tax ID"
                placeholder="Optional during draft"
                error={errors.tax_id?.message}
                {...register('tax_id')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Business Email"
                type="email"
                placeholder="contact@yourbusiness.et"
                error={errors.contact_email?.message}
                {...register('contact_email')}
              />
              <Input
                label="Business Phone"
                type="tel"
                placeholder="+251911000000"
                error={errors.contact_phone?.message}
                {...register('contact_phone')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <Input
                label="Region"
                placeholder="Addis Ababa"
                error={errors.region?.message}
                {...register('region')}
              />
              <Input
                label="City"
                placeholder="Addis Ababa"
                error={errors.city?.message}
                {...register('city')}
              />
              <Input
                label="Street Address"
                placeholder="Bole Road, Bldg 12"
                error={errors.address_line?.message}
                {...register('address_line')}
              />
            </div>

            <Input
              label="Website (optional)"
              type="url"
              placeholder="https://yourbusiness.et"
              error={errors.website?.message}
              {...register('website')}
            />

            <div className="flex flex-col gap-1.5">
              <label htmlFor="description" className="text-sm font-medium text-foreground">
                Business Description
              </label>
              <textarea
                id="description"
                rows={3}
                placeholder="Briefly describe your business and offerings..."
                className="w-full rounded-lg border border-input bg-card px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                {...register('description')}
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
              <Link to="/" className="text-sm font-medium text-muted-foreground hover:text-foreground">
                Cancel
              </Link>
              <div className="flex flex-wrap gap-2">
                <Button
                  type="submit"
                  variant="outline"
                  isLoading={isLoading}
                  onClick={() => setValue('submit_now', false)}
                >
                  Save as Draft
                </Button>
                <Button
                  type="submit"
                  isLoading={isLoading}
                  onClick={() => setValue('submit_now', true)}
                >
                  Submit for Verification
                </Button>
              </div>
            </div>
          </form>
        </Card>
      </div>
    </div>
  );
}
