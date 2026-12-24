import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { LuMapPin, LuPlus, LuTrash2 } from 'react-icons/lu';
import {
  useCreateCustomerAddressMutation,
  useDeleteCustomerAddressMutation,
  useGetCustomerProfileQuery,
  useListCustomerAddressesQuery,
  useUpdateCustomerProfileMutation,
} from '@/api/marketplaceApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import {
  customerAddressSchema,
  type CustomerAddressFormValues,
} from '@/schemas/marketplace';
import { extractApiErrorMessage } from '@/utils/errors';

export function CustomerAccountPage() {
  const { data: profRes, isLoading: loadingProf } = useGetCustomerProfileQuery();
  const { data: addrRes, isLoading: loadingAddrs } = useListCustomerAddressesQuery();
  const [updateProfile, { isLoading: savingProf }] = useUpdateCustomerProfileMutation();
  const [createAddress, { isLoading: savingAddr }] = useCreateCustomerAddressMutation();
  const [deleteAddress] = useDeleteCustomerAddressMutation();

  const [city, setCity] = useState('');
  const [showAddrForm, setShowAddrForm] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const profile = profRes?.data;
  const addresses = addrRes?.data.results ?? [];

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CustomerAddressFormValues>({
    resolver: zodResolver(customerAddressSchema),
    defaultValues: {
      label: 'Home',
      recipient_name: '',
      phone_number: '',
      region: 'Addis Ababa',
      city: 'Addis Ababa',
      subcity: '',
      address_line: '',
      delivery_notes: '',
      is_default: false,
    },
  });

  const handleSaveProfile = async () => {
    setFeedback(null);
    try {
      await updateProfile({
        default_shipping_city: city || profile?.default_shipping_city || '',
      }).unwrap();
      setFeedback({ type: 'success', text: 'Customer preferences updated.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to save preferences.') });
    }
  };

  const onCreateAddress = async (values: CustomerAddressFormValues) => {
    setFeedback(null);
    try {
      await createAddress(values).unwrap();
      reset();
      setShowAddrForm(false);
      setFeedback({ type: 'success', text: 'Delivery address saved.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Failed to save address.') });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Customer Account</h1>
        <p className="text-xs text-muted-foreground">
          Manage your marketplace preferences and saved delivery addresses.
        </p>
      </div>

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      <Card className="p-6">
        <h2 className="text-base font-semibold text-foreground">Profile</h2>
        {loadingProf ? (
          <p className="mt-2 text-xs text-muted-foreground">Loading profile...</p>
        ) : profile ? (
          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <p className="text-xs text-muted-foreground">Account</p>
              <p className="text-sm font-medium text-foreground">
                {profile.first_name} {profile.last_name} ({profile.email})
              </p>
            </div>
            <Input
              label="Default Delivery City"
              defaultValue={profile.default_shipping_city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="e.g., Addis Ababa"
            />
            <div className="flex items-end">
              <Button isLoading={savingProf} onClick={handleSaveProfile}>
                Save Preferences
              </Button>
            </div>
          </div>
        ) : null}
      </Card>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-foreground">Saved Delivery Addresses</h2>
          <Button size="sm" onClick={() => setShowAddrForm((v) => !v)}>
            <LuPlus className="h-4 w-4" aria-hidden="true" />
            <span>{showAddrForm ? 'Close' : 'Add Address'}</span>
          </Button>
        </div>

        {showAddrForm && (
          <Card className="p-6">
            <form onSubmit={handleSubmit(onCreateAddress)} noValidate className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <Input label="Label" error={errors.label?.message} {...register('label')} />
                <Input
                  label="Recipient Name"
                  error={errors.recipient_name?.message}
                  {...register('recipient_name')}
                />
                <Input
                  label="Phone Number"
                  placeholder="+251911000000"
                  error={errors.phone_number?.message}
                  {...register('phone_number')}
                />
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <Input label="Region" error={errors.region?.message} {...register('region')} />
                <Input label="City" error={errors.city?.message} {...register('city')} />
                <Input label="Subcity" error={errors.subcity?.message} {...register('subcity')} />
              </div>
              <Input
                label="Street / Landmark Address"
                error={errors.address_line?.message}
                {...register('address_line')}
              />
              <label className="inline-flex items-center gap-2 text-sm text-foreground">
                <input type="checkbox" {...register('is_default')} />
                <span>Set as default address</span>
              </label>
              <div className="flex justify-end">
                <Button type="submit" isLoading={savingAddr}>
                  Save Address
                </Button>
              </div>
            </form>
          </Card>
        )}

        {loadingAddrs ? (
          <p className="text-xs text-muted-foreground">Loading addresses...</p>
        ) : addresses.length === 0 ? (
          <Card className="p-6 text-center text-xs text-muted-foreground">
            No saved addresses yet.
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {addresses.map((addr) => (
              <Card key={addr.id} className="flex items-start justify-between gap-3 p-4">
                <div>
                  <div className="flex items-center gap-2">
                    <LuMapPin className="h-4 w-4 text-primary" aria-hidden="true" />
                    <span className="font-semibold text-foreground">{addr.label}</span>
                    {addr.is_default && (
                      <span className="rounded-full bg-accent px-2 py-0.5 text-[10px] font-semibold text-primary">
                        Default
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-sm text-foreground">{addr.recipient_name}</p>
                  <p className="text-xs text-muted-foreground">
                    {addr.address_line}, {addr.city}
                  </p>
                  <p className="text-xs text-muted-foreground">{addr.phone_number}</p>
                </div>
                <button
                  type="button"
                  onClick={() => deleteAddress(addr.id)}
                  aria-label={`Delete ${addr.label}`}
                  className="rounded p-1.5 text-muted-foreground hover:bg-error/10 hover:text-error"
                >
                  <LuTrash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
