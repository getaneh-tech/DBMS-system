import { useState } from 'react';
import { LuPlus, LuShieldCheck } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import { useListUsersQuery } from '@/api/phase1Api';
import {
  useAssignRoleToUserMutation,
  useCreatePlatformRoleMutation,
  useListAllPermissionsQuery,
  useListPlatformRolesQuery,
} from '@/api/platformApi';

export function AdminPermissionsPage() {
  const { data: rolesResp, isLoading } = useListPlatformRolesQuery();
  const { data: permsResp } = useListAllPermissionsQuery();
  const { data: usersResp } = useListUsersQuery({ page_size: 50 });
  const [createRole, { isLoading: creating }] = useCreatePlatformRoleMutation();
  const [assignRole, { isLoading: assigning }] = useAssignRoleToUserMutation();

  const roles = rolesResp?.data?.results ?? [];
  const permissions = permsResp?.data?.results ?? [];
  const users = usersResp?.data?.results ?? [];

  const [roleName, setRoleName] = useState('');
  const [roleSlug, setRoleSlug] = useState('');
  const [roleScope, setRoleScope] = useState<'platform' | 'tenant' | 'customer'>('platform');
  const [selectedUserId, setSelectedUserId] = useState('');
  const [selectedRoleId, setSelectedRoleId] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleCreateRole = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!roleName.trim() || !roleSlug.trim()) return;
    setFeedback(null);
    try {
      await createRole({
        name: roleName.trim(),
        slug: roleSlug.trim().toLowerCase(),
        scope: roleScope,
      }).unwrap();
      setRoleName('');
      setRoleSlug('');
      setFeedback('Role created.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to create role.');
    }
  };

  const handleAssignRole = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedUserId || !selectedRoleId) return;
    setFeedback(null);
    try {
      await assignRole({ user_id: selectedUserId, role_id: selectedRoleId, tenant_id: null }).unwrap();
      setFeedback('Role assigned to user.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to assign role.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Roles &amp; PBAC Permissions</h1>
        <p className="text-sm text-slate-500">
          Inspect permission catalogs, create custom roles, and manage platform role assignments.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Can permission="roles.manage" scope="platform">
          <form
            onSubmit={handleCreateRole}
            className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <LuPlus className="h-4 w-4 text-blue-600" />
              Create Custom Role
            </h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <input
                type="text"
                required
                value={roleName}
                onChange={(e) => setRoleName(e.target.value)}
                placeholder="Role name"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <input
                type="text"
                required
                value={roleSlug}
                onChange={(e) => setRoleSlug(e.target.value)}
                placeholder="role-slug"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <select
                value={roleScope}
                onChange={(e) =>
                  setRoleScope(e.target.value as 'platform' | 'tenant' | 'customer')
                }
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="platform">Platform</option>
                <option value="tenant">Tenant</option>
                <option value="customer">Customer</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={creating}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              {creating ? 'Creating...' : 'Create Role'}
            </button>
          </form>
        </Can>

        <Can permission="permissions.assign" scope="platform">
          <form
            onSubmit={handleAssignRole}
            className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <LuShieldCheck className="h-4 w-4 text-blue-600" />
              Assign Platform Role
            </h2>
            <div className="grid gap-3 sm:grid-cols-2">
              <select
                required
                value={selectedUserId}
                onChange={(e) => setSelectedUserId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="">Select User</option>
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.email}
                  </option>
                ))}
              </select>
              <select
                required
                value={selectedRoleId}
                onChange={(e) => setSelectedRoleId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="">Select Role</option>
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name} ({r.scope})
                  </option>
                ))}
              </select>
            </div>
            <button
              type="submit"
              disabled={assigning}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              {assigning ? 'Assigning...' : 'Assign Role'}
            </button>
          </form>
        </Can>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-bold text-slate-900">
          Defined Roles ({roles.length}) • Total Permissions ({permissions.length})
        </h2>
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading roles...</p>
        ) : (
          <div className="space-y-3">
            {roles.map((r) => (
              <div key={r.id} className="rounded-lg border border-slate-200 p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-semibold text-slate-900">{r.name}</span>
                    <span className="ml-2 font-mono text-xs text-slate-500">{r.slug}</span>
                  </div>
                  <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-blue-700">
                    {r.scope} • {r.permissions.length} perms
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
