import { Link } from 'react-router-dom';
import { LuHeartOff, LuShoppingBag } from 'react-icons/lu';
import { useGetMyFavoritesQuery, useRemoveFavoriteMutation } from '@/api/engagementApi';

export function WishlistPage() {
  const { data, isLoading, isError } = useGetMyFavoritesQuery();
  const [removeFavorite, { isLoading: removing }] = useRemoveFavoriteMutation();
  const favorites = data?.data ?? [];

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Saved Products (Favorites)</h1>
          <p className="text-sm text-slate-500">
            Products you saved for later viewing and purchase.
          </p>
        </div>
        <Link
          to="/shop"
          className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          Browse Marketplace
        </Link>
      </div>

      {isLoading && <p className="text-sm text-slate-500">Loading saved products...</p>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load your saved products.
        </div>
      )}

      {!isLoading && !isError && favorites.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center">
          <LuShoppingBag className="mx-auto h-10 w-10 text-slate-300" />
          <h2 className="mt-3 text-base font-semibold text-slate-900">No saved products yet</h2>
          <p className="mt-1 text-sm text-slate-500">
            Save products from any product page to revisit them here.
          </p>
          <Link
            to="/shop"
            className="mt-4 inline-flex rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Explore Products
          </Link>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {favorites.map((fav) => (
          <div
            key={fav.id}
            className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <div>
              <Link
                to={`/products/${fav.product}`}
                className="text-base font-semibold text-slate-900 hover:text-blue-600"
              >
                {fav.product_name}
              </Link>
              <p className="mt-1 text-xs text-slate-500">Sold by {fav.business_name}</p>
              <p className="mt-2 text-lg font-bold text-blue-700">
                {fav.currency} {fav.effective_price}
              </p>
              {!fav.is_available && (
                <span className="mt-1 inline-block rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-700">
                  Currently Unavailable
                </span>
              )}
            </div>
            <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
              <Link
                to={`/products/${fav.product}`}
                className="text-xs font-semibold text-blue-600 hover:underline"
              >
                View Product
              </Link>
              <button
                type="button"
                disabled={removing}
                onClick={() => removeFavorite(fav.product)}
                className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100"
              >
                <LuHeartOff className="h-3.5 w-3.5" /> Remove
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
