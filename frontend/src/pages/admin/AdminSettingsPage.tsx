import { useEffect, useState } from 'react';
import { LuSave } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import {
  useGetPlatformSettingsQuery,
  useUpdatePlatformSettingsMutation,
} from '@/api/platformApi';

export function AdminSettingsPage() {
  const { data, isLoading } = useGetPlatformSettingsQuery();
  const [updateSettings, { isLoading: saving }] = useUpdatePlatformSettingsMutation();

  const settings = data?.data;
  const [platformName, setPlatformName] = useState('');
  const [supportEmail, setSupportEmail] = useState('');
  const [taxRate, setTaxRate] = useState('15.00');
  const [allowCustomerReg, setAllowCustomerReg] = useState(true);
  const [allowBusinessReg, setAllowBusinessReg] = useState(true);
  const [maintenanceMode, setMaintenanceMode] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    if (settings) {
      setPlatformName(settings.platform_name);
      setSupportEmail(settings.support_email);
      setTaxRate(settings.default_tax_rate_percent);
      setAllowCustomerReg(settings.allow_customer_registrations);
      setAllowBusinessReg(settings.allow_business_registrations);
      setMaintenanceMode(settings.maintenance_mode);
    }
  }, [settings]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      await updateSettings({
        platform_name: platformName.trim(),
        support_email: supportEmail.trim(),
        default_tax_rate_percent: taxRate,
        allow_customer_registrations: allowCustomerReg,
        allow_business_registrations: allowBusinessReg,
        maintenance_mode: maintenanceMode,
      }).unwrap();
      setFeedback('Platform settings saved and recorded in audit log.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to update platform settings.');
    }
  };

  if (isLoading) {
    return <p className="text-sm text-slate-500">Loading platform settings...</p>;
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">System Rules &amp; Platform Settings</h1>
        <p className="text-sm text-slate-500">
          Configure global platform identity, registration policies, default tax rate, and maintenance mode.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Platform Name</label>
            <input
              type="text"
              required
              value={platformName}
              onChange={(e) => setPlatformName(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Support Email</label>
            <input
              type="email"
              required
              value={supportEmail}
              onChange={(e) => setSupportEmail(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">
              Default Tax Rate (%)
            </label>
            <input
              type="number"
              step="0.01"
              min="0"
              max="100"
              value={taxRate}
              onChange={(e) => setTaxRate(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Currency</label>
            <input
              type="text"
              disabled
              value={settings?.default_currency ?? 'ETB'}
              className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-500"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Country</label>
            <input
              type="text"
              disabled
              value={settings?.default_country ?? 'ET'}
              className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-500"
            />
          </div>
        </div>

        <div className="space-y-2 pt-2 text-sm">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={allowCustomerReg}
              onChange={(e) => setAllowCustomerReg(e.target.checked)}
            />
            <span>Allow new customer registrations</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={allowBusinessReg}
              onChange={(e) => setAllowBusinessReg(e.target.checked)}
            />
            <span>Allow new business registrations</span>
          </label>
          <label className="flex items-center gap-2 text-rose-700">
            <input
              type="checkbox"
              checked={maintenanceMode}
              onChange={(e) => setMaintenanceMode(e.target.checked)}
            />
            <span>Enable platform maintenance mode</span>
          </label>
        </div>

        <div className="flex items-center justify-between border-t border-slate-100 pt-4">
          <span className="text-xs text-slate-500">
            {settings?.updated_by_email
              ? `Last updated by ${settings.updated_by_email}`
              : 'Default configuration'}
          </span>
          <Can permission="platform.settings.manage" scope="platform">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <LuSave className="h-3.5 w-3.5" />
              {saving ? 'Saving...' : 'Save Settings'}
            </button>
          </Can>
        </div>
      </form>
    </div>
  );
}
