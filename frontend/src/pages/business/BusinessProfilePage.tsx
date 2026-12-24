import { useEffect, useState, type ChangeEvent } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { LuDownload, LuSend, LuUpload } from 'react-icons/lu';
import {
  useGetCurrentBusinessProfileQuery,
  useListBusinessCategoriesQuery,
  useListCurrentBusinessDocumentsQuery,
  useListCurrentBusinessHistoryQuery,
  useSubmitCurrentBusinessMutation,
  useUpdateCurrentBusinessProfileMutation,
  useUploadBusinessDocumentMutation,
} from '@/api/businessApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { APP_URLS } from '@/config/appUrls';
import { usePermissions } from '@/hooks/usePermissions';
import {
  businessProfileUpdateSchema,
  type BusinessProfileUpdateValues,
} from '@/schemas/business';
import type { DocumentType } from '@/types/business';
import { extractApiErrorMessage } from '@/utils/errors';

export function BusinessProfilePage() {
  const { can } = usePermissions();
  const canUpdate = can('business.profile.update', 'tenant');

  const { data: profileRes, isLoading, isError } = useGetCurrentBusinessProfileQuery();
  const { data: catRes } = useListBusinessCategoriesQuery();
  const { data: docsRes } = useListCurrentBusinessDocumentsQuery();
  const { data: historyRes } = useListCurrentBusinessHistoryQuery();

  const [updateProfile, { isLoading: saving }] = useUpdateCurrentBusinessProfileMutation();
  const [submitBusiness, { isLoading: submitting }] = useSubmitCurrentBusinessMutation();
  const [uploadDoc, { isLoading: uploading }] = useUploadBusinessDocumentMutation();

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [docType, setDocType] = useState<DocumentType>('business_license');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const profile = profileRes?.data;
  const categories = catRes?.data.results ?? [];
  const documents = docsRes?.data.results ?? [];
  const history = historyRes?.data.results ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<BusinessProfileUpdateValues>({
    resolver: zodResolver(businessProfileUpdateSchema),
  });

  useEffect(() => {
    if (profile) {
      reset({
        category: profile.category,
        legal_name: profile.legal_name,
        display_name: profile.display_name,
        business_type: profile.business_type,
        registration_number: profile.registration_number,
        tax_id: profile.tax_id,
        contact_email: profile.contact_email,
        contact_phone: profile.contact_phone,
        website: profile.website,
        region: profile.region,
        city: profile.city,
        address_line: profile.address_line,
        description: profile.description,
        return_policy: profile.return_policy,
      });
    }
  }, [profile, reset]);

  const onSave = async (values: BusinessProfileUpdateValues) => {
    setFeedback(null);
    try {
      await updateProfile(values).unwrap();
      setFeedback({ type: 'success', text: 'Business profile updated successfully.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to save profile.') });
    }
  };

  const onSubmitReview = async () => {
    setFeedback(null);
    try {
      await submitBusiness({}).unwrap();
      setFeedback({ type: 'success', text: 'Application submitted for administrator review.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Submission failed.') });
    }
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    setSelectedFile(e.target.files?.[0] ?? null);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setFeedback(null);
    try {
      await uploadDoc({ document_type: docType, file: selectedFile }).unwrap();
      setSelectedFile(null);
      setFeedback({ type: 'success', text: 'Verification document uploaded securely.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Document upload failed.') });
    }
  };

  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Loading business profile...</p>;
  }

  if (isError || !profile) {
    return (
      <Alert variant="info">
        No business profile is attached to this tenant yet. Register your business to complete
        onboarding.
      </Alert>
    );
  }

  const canSubmit =
    canUpdate &&
    (profile.verification_status === 'draft' ||
      profile.verification_status === 'more_info_required');

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Business Profile &amp; Verification
          </h1>
          <p className="text-xs text-muted-foreground">
            Manage registration details, verification evidence, and marketplace eligibility.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={profile.verification_status} />
          {canSubmit && (
            <Button size="sm" isLoading={submitting} onClick={onSubmitReview}>
              <LuSend className="h-4 w-4" aria-hidden="true" />
              <span>
                {profile.verification_status === 'draft'
                  ? 'Submit for Review'
                  : 'Resubmit Application'}
              </span>
            </Button>
          )}
        </div>
      </div>

      {profile.decision_notes && (
        <Alert
          variant={
            profile.verification_status === 'approved'
              ? 'success'
              : profile.verification_status === 'more_info_required'
                ? 'warning'
                : 'error'
          }
        >
          <strong>Reviewer note:</strong> {profile.decision_notes}
        </Alert>
      )}

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <Card className="p-6 xl:col-span-2">
          <h2 className="mb-4 text-base font-semibold text-foreground">Business Details</h2>
          <form onSubmit={handleSubmit(onSave)} noValidate className="space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Legal Name"
                disabled={!canUpdate}
                error={errors.legal_name?.message}
                {...register('legal_name')}
              />
              <Input
                label="Display Name"
                disabled={!canUpdate}
                error={errors.display_name?.message}
                {...register('display_name')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="profile-category" className="text-sm font-medium text-foreground">
                  Category
                </label>
                <select
                  id="profile-category"
                  disabled={!canUpdate}
                  className="h-10 rounded-lg border border-input bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-60"
                  {...register('category')}
                >
                  {categories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name}
                    </option>
                  ))}
                </select>
              </div>
              <Input
                label="Business Type"
                disabled={!canUpdate}
                error={errors.business_type?.message}
                {...register('business_type')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Registration Number"
                disabled={!canUpdate}
                error={errors.registration_number?.message}
                {...register('registration_number')}
              />
              <Input
                label="TIN / Tax ID"
                disabled={!canUpdate}
                error={errors.tax_id?.message}
                {...register('tax_id')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Contact Email"
                type="email"
                disabled={!canUpdate}
                error={errors.contact_email?.message}
                {...register('contact_email')}
              />
              <Input
                label="Contact Phone"
                type="tel"
                disabled={!canUpdate}
                error={errors.contact_phone?.message}
                {...register('contact_phone')}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <Input
                label="Region"
                disabled={!canUpdate}
                error={errors.region?.message}
                {...register('region')}
              />
              <Input
                label="City"
                disabled={!canUpdate}
                error={errors.city?.message}
                {...register('city')}
              />
              <Input
                label="Address"
                disabled={!canUpdate}
                error={errors.address_line?.message}
                {...register('address_line')}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="profile-desc" className="text-sm font-medium text-foreground">
                Description
              </label>
              <textarea
                id="profile-desc"
                rows={3}
                disabled={!canUpdate}
                className="w-full rounded-lg border border-input bg-card px-3 py-2 text-sm text-foreground disabled:opacity-60"
                {...register('description')}
              />
            </div>

            {canUpdate && (
              <div className="flex justify-end">
                <Button type="submit" isLoading={saving}>
                  Save Changes
                </Button>
              </div>
            )}
          </form>
        </Card>

        <div className="space-y-6">
          <Card className="p-5">
            <h2 className="text-base font-semibold text-foreground">Verification Documents</h2>
            <p className="mt-1 text-xs text-muted-foreground">
              Stored privately (PDF, JPG, PNG, WEBP, max 5 MB). Accessible only to authorized team
              members and platform reviewers.
            </p>

            {canUpdate && (
              <div className="mt-4 space-y-3 border-b border-border pb-4">
                <select
                  aria-label="Document type"
                  value={docType}
                  onChange={(e) => setDocType(e.target.value as DocumentType)}
                  className="h-9 w-full rounded-lg border border-input bg-card px-2.5 text-sm text-foreground"
                >
                  <option value="business_license">Business License</option>
                  <option value="tin_certificate">TIN Certificate</option>
                  <option value="owner_id">Owner ID / Passport</option>
                  <option value="tax_clearance">Tax Clearance</option>
                  <option value="other">Other</option>
                </select>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png,.webp"
                  onChange={handleFileChange}
                  className="block w-full text-xs text-muted-foreground file:mr-3 file:rounded-md file:border file:border-border file:bg-accent file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-primary"
                />
                <Button
                  size="sm"
                  className="w-full"
                  disabled={!selectedFile}
                  isLoading={uploading}
                  onClick={handleUpload}
                >
                  <LuUpload className="h-4 w-4" aria-hidden="true" />
                  <span>Upload Evidence</span>
                </Button>
              </div>
            )}

            <ul className="mt-4 space-y-2.5">
              {documents.length === 0 ? (
                <li className="text-xs text-muted-foreground">No documents uploaded yet.</li>
              ) : (
                documents.map((doc) => (
                  <li
                    key={doc.id}
                    className="flex items-center justify-between gap-2 rounded-lg border border-border bg-muted/30 p-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium text-foreground">
                        {doc.original_filename}
                      </p>
                      <p className="text-[11px] capitalize text-muted-foreground">
                        {doc.document_type.replace(/_/g, ' ')}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <StatusBadge status={doc.status} />
                      <a
                        href={`${APP_URLS.apiBaseUrl}/businesses/documents/${doc.id}/download/`}
                        className="rounded p-1 text-primary hover:bg-accent"
                        aria-label={`Download ${doc.original_filename}`}
                      >
                        <LuDownload className="h-4 w-4" aria-hidden="true" />
                      </a>
                    </div>
                  </li>
                ))
              )}
            </ul>
          </Card>

          <Card className="p-5">
            <h2 className="text-base font-semibold text-foreground">Verification History</h2>
            <ul className="mt-3 space-y-3">
              {history.length === 0 ? (
                <li className="text-xs text-muted-foreground">No transitions recorded yet.</li>
              ) : (
                history.map((item) => (
                  <li key={item.id} className="border-l-2 border-primary/40 pl-3">
                    <div className="flex items-center gap-2">
                      <StatusBadge status={item.to_status} />
                      <span className="text-[11px] text-muted-foreground">
                        {new Date(item.created_at).toLocaleString()}
                      </span>
                    </div>
                    {item.notes && (
                      <p className="mt-1 text-xs text-muted-foreground">{item.notes}</p>
                    )}
                  </li>
                ))
              )}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
