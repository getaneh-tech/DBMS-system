import { useState } from 'react';
import { Link } from 'react-router-dom';
import { LuMinus, LuPlus, LuShoppingCart, LuStore, LuTrash2 } from 'react-icons/lu';
import {
  useClearCartMutation,
  useGetCartQuery,
  useRemoveCartItemMutation,
  useUpdateCartItemMutation,
} from '@/api/marketplaceApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { extractApiErrorMessage } from '@/utils/errors';

export function CartPage() {
  const { data, isLoading } = useGetCartQuery();
  const [updateItem] = useUpdateCartItemMutation();
  const [removeItem] = useRemoveCartItemMutation();
  const [clearCart, { isLoading: clearing }] = useClearCartMutation();
  const [error, setError] = useState<string | null>(null);

  const cart = data?.data;

  const handleQty = async (id: string, nextQty: number) => {
    setError(null);
    try {
      await updateItem({ id, quantity: nextQty }).unwrap();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not update quantity.'));
    }
  };

  const handleRemove = async (id: string) => {
    setError(null);
    try {
      await removeItem(id).unwrap();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not remove item.'));
    }
  };

  const handleClear = async () => {
    setError(null);
    try {
      await clearCart().unwrap();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not clear cart.'));
    }
  };

  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Loading shopping cart...</p>;
  }

  if (!cart || cart.vendor_groups.length === 0) {
    return (
      <Card className="p-10 text-center">
        <LuShoppingCart className="mx-auto h-12 w-12 text-muted-foreground/50" aria-hidden="true" />
        <h1 className="mt-3 text-xl font-bold text-foreground">Your shopping cart is empty</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Discover products from verified businesses across the DBMS marketplace.
        </p>
        <Link to="/" className="mt-6 inline-block">
          <Button>Browse Marketplace</Button>
        </Link>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">
            Shopping Cart ({cart.total_items} item{cart.total_items === 1 ? '' : 's'})
          </h1>
          <p className="text-xs text-muted-foreground">
            Items are grouped by seller with authoritative server-calculated totals.
          </p>
        </div>
        <Button variant="outline" size="sm" isLoading={clearing} onClick={handleClear}>
          Clear Cart
        </Button>
      </div>

      {error && <Alert variant="error">{error}</Alert>}
      {cart.has_unavailable_items && (
        <Alert variant="warning">
          Some items in your cart are unavailable or exceed current stock. Update or remove them
          before checkout.
        </Alert>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {cart.vendor_groups.map((group) => (
            <Card key={group.business_id} className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-border bg-accent/50 px-5 py-3">
                <span className="inline-flex items-center gap-2 text-sm font-semibold text-foreground">
                  <LuStore className="h-4 w-4 text-primary" aria-hidden="true" />
                  <span>{group.business_name}</span>
                </span>
                <span className="text-xs font-semibold text-primary">
                  Seller Subtotal: {cart.currency} {group.subtotal}
                </span>
              </div>

              <ul className="divide-y divide-border">
                {group.items.map((item) => (
                  <li key={item.id} className="flex flex-wrap items-center justify-between gap-4 p-4">
                    <div className="min-w-0 flex-1">
                      <Link
                        to={`/products/${item.product_id}`}
                        className="font-medium text-foreground hover:text-primary"
                      >
                        {item.product_name}
                      </Link>
                      <p className="text-xs text-muted-foreground">
                        {item.currency} {item.unit_price} each
                      </p>
                      {!item.is_available && (
                        <p className="mt-1 text-xs font-medium text-error">
                          {item.unavailable_reason}
                        </p>
                      )}
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        aria-label={`Decrease quantity for ${item.product_name}`}
                        onClick={() => handleQty(item.id, item.quantity - 1)}
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-card hover:bg-accent"
                      >
                        <LuMinus className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                      <span className="w-8 text-center text-sm font-medium">{item.quantity}</span>
                      <button
                        type="button"
                        aria-label={`Increase quantity for ${item.product_name}`}
                        onClick={() => handleQty(item.id, item.quantity + 1)}
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-card hover:bg-accent"
                      >
                        <LuPlus className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    </div>

                    <div className="flex items-center gap-3">
                      <span className="min-w-[90px] text-right text-sm font-semibold text-foreground">
                        {item.currency} {item.line_subtotal}
                      </span>
                      <button
                        type="button"
                        aria-label={`Remove ${item.product_name}`}
                        onClick={() => handleRemove(item.id)}
                        className="rounded p-1.5 text-muted-foreground hover:bg-error/10 hover:text-error"
                      >
                        <LuTrash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
          ))}
        </div>

        <Card className="h-fit space-y-4 p-6">
          <h2 className="text-base font-semibold text-foreground">Cart Summary</h2>
          <div className="flex items-center justify-between border-t border-border pt-3 text-sm">
            <span className="text-muted-foreground">Items Subtotal</span>
            <span className="text-lg font-bold text-primary">
              {cart.currency} {cart.subtotal}
            </span>
          </div>
          <Link
            to="/checkout"
            aria-disabled={cart.has_unavailable_items}
            className={`inline-flex w-full items-center justify-center rounded-lg bg-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground transition hover:opacity-95 ${
              cart.has_unavailable_items ? 'pointer-events-none opacity-50' : ''
            }`}
          >
            Proceed to Checkout
          </Link>
          <p className="text-[11px] text-muted-foreground">
            Totals and stock availability are verified on the server at checkout.
          </p>
        </Card>
      </div>
    </div>
  );
}
