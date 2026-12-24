import { useState } from 'react';
import { LuSearch } from 'react-icons/lu';
import {
  useListAdminProductsQuery,
  useModerateAdminProductMutation,
} from '@/api/marketplaceApi';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { usePermissions } from '@/hooks/usePermissions';
import { extractApiErrorMessage } from '@/utils/errors';

export function AdminProductsPage() {
  const { can } = usePermissions();
  const canModerate = can('products.moderate', 'platform');
  const [search, setSearch] = useState('');
  const [notesById, setNotesById] = useState<Record<string, string>>({});
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const { data, isLoading } = useListAdminProductsQuery({ search: search.trim() || undefined });
  const [moderate] = useModerateAdminProductMutation();
  const products = data?.data.results ?? [];

  const handleModerate = async (id: string, hide: boolean) => {
    setFeedback(null);
    try {
      await moderate({
        id,
        hide,
        notes: notesById[id] || (hide ? 'Policy violation' : 'Restored'),
      }).unwrap();
      setFeedback({
        type: 'success',
        text: hide ? 'Product hidden from public marketplace.' : 'Product restored.',
      });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Moderation failed.') });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-primary">Product Moderation</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Review seller listings across the marketplace and hide policy-violating items.
          </p>
        </div>
        <div className="relative">
          <LuSearch
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
            aria-hidden="true"
          />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search product or business..."
            className="h-9 rounded-lg border border-input bg-card pl-9 pr-3 text-sm text-foreground"
          />
        </div>
      </div>

      {feedback && (
        <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>{feedback.text}</Alert>
      )}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-left text-sm">
            <thead className="bg-accent text-xs font-semibold text-accent-foreground">
              <tr>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Business</th>
                <th className="px-4 py-3">Price</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Moderation</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-xs text-muted-foreground">
                    Loading products...
                  </td>
                </tr>
              ) : products.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-xs text-muted-foreground">
                    No products found.
                  </td>
                </tr>
              ) : (
                products.map((prod) => (
                  <tr key={prod.id}>
                    <td className="px-4 py-3">
                      <p className="font-medium text-foreground">{prod.name}</p>
                      <p className="text-xs text-muted-foreground">{prod.category_name}</p>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">{prod.business_name}</td>
                    <td className="px-4 py-3 font-medium text-foreground">
                      {prod.currency} {prod.effective_price}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={prod.status} />
                    </td>
                    <td className="px-4 py-3 text-xs">
                      {prod.is_moderated_hidden ? (
                        <span className="font-medium text-error">Hidden</span>
                      ) : (
                        <span className="text-success">Clear</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {canModerate && (
                        <div className="flex items-center justify-end gap-2">
                          <input
                            type="text"
                            placeholder="Moderation note"
                            value={notesById[prod.id] ?? ''}
                            onChange={(e) =>
                              setNotesById((prev) => ({ ...prev, [prod.id]: e.target.value }))
                            }
                            className="h-8 w-36 rounded border border-input bg-card px-2 text-xs"
                          />
                          <Button
                            size="sm"
                            variant={prod.is_moderated_hidden ? 'outline' : 'destructive'}
                            onClick={() => handleModerate(prod.id, !prod.is_moderated_hidden)}
                          >
                            {prod.is_moderated_hidden ? 'Restore' : 'Hide'}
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
