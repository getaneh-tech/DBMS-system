import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  LuArrowRight,
  LuChevronRight,
  LuHeadphones,
  LuPackage,
  LuRefreshCw,
  LuShieldCheck,
  LuShoppingCart,
  LuTag,
  LuTruck,
} from 'react-icons/lu';
import {
  useAddToCartMutation,
  useListMarketplaceProductsQuery,
  useListPublicCategoriesQuery,
} from '@/api/marketplaceApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { useAuth } from '@/hooks/useAuth';
import { extractApiErrorMessage } from '@/utils/errors';

const TRUST_ITEMS = [
  { icon: LuTruck, title: 'Fast Delivery', subtitle: 'Nationwide fulfillment options' },
  { icon: LuShieldCheck, title: 'Secure Payments', subtitle: 'Verified provider callbacks' },
  { icon: LuRefreshCw, title: 'Easy Returns', subtitle: 'Transparent return policies' },
  { icon: LuHeadphones, title: '24/7 Support', subtitle: 'Dedicated help & dispute desk' },
];

interface CustomerHomePageProps {
  sectionTitle?: string;
}

export function CustomerHomePage({ sectionTitle }: CustomerHomePageProps) {
  const [searchParams, setSearchParams] = useSearchParams();
  const { isAuthenticated } = useAuth();

  const search = searchParams.get('search') ?? '';
  const selectedCategory = searchParams.get('category') ?? '';
  const [minPrice, setMinPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [inStockOnly, setInStockOnly] = useState(false);
  const [ordering, setOrdering] = useState('-published_at');
  const [cartFeedback, setCartFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const { data: catRes } = useListPublicCategoriesQuery();
  const { data: prodRes, isLoading, isError } = useListMarketplaceProductsQuery({
    search: search || undefined,
    category: selectedCategory || undefined,
    min_price: minPrice || undefined,
    max_price: maxPrice || undefined,
    in_stock: inStockOnly || undefined,
    ordering,
    page_size: 20,
  });
  const [addToCart, { isLoading: adding }] = useAddToCartMutation();

  const categories = catRes?.data.results ?? [];
  const topCategories = categories.filter((c) => !c.parent);
  const products = prodRes?.data.results ?? [];
  const totalCount = prodRes?.data.count ?? 0;

  const selectCategory = (categoryId: string) => {
    const next = new URLSearchParams(searchParams);
    if (categoryId) {
      next.set('category', categoryId);
    } else {
      next.delete('category');
    }
    setSearchParams(next);
  };

  const handleAddToCart = async (productId: string) => {
    setCartFeedback(null);
    try {
      await addToCart({ product_id: productId, quantity: 1 }).unwrap();
      setCartFeedback({ type: 'success', text: 'Added to your shopping cart.' });
    } catch (err) {
      setCartFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Could not add item.') });
    }
  };

  if (sectionTitle) {
    return (
      <Card className="p-8 text-center">
        <p className="text-xs font-semibold uppercase tracking-wider text-primary">
          DBMS Public Marketplace
        </p>
        <h1 className="mt-2 text-2xl font-bold text-foreground">{sectionTitle}</h1>
        <p className="mx-auto mt-2 max-w-lg text-sm text-muted-foreground">
          This section launches in a later phase. Browse live products and manage your shopping cart
          from the marketplace home and shop pages.
        </p>
        <div className="mt-6">
          <Link to="/shop">
            <Button>Browse Live Products</Button>
          </Link>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-8">
      {/* Top Category Sidebar + Hero Banner */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[224px_1fr]">
        <Card className="hidden overflow-hidden lg:block">
          <ul className="divide-y divide-border/60">
            {topCategories.slice(0, 9).map((category) => (
              <li key={category.id}>
                <button
                  type="button"
                  onClick={() => selectCategory(category.id)}
                  className={`flex w-full items-center gap-3 px-4 py-2.5 text-left text-sm transition-colors hover:bg-accent hover:text-primary ${
                    selectedCategory === category.id
                      ? 'bg-accent font-semibold text-primary'
                      : 'text-foreground/85'
                  }`}
                >
                  <LuTag className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                  <span className="truncate">{category.name}</span>
                </button>
              </li>
            ))}
            <li>
              <button
                type="button"
                onClick={() => selectCategory('')}
                className="flex w-full items-center justify-between px-4 py-3 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-primary"
              >
                <span>View All Categories</span>
                <LuArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            </li>
          </ul>
        </Card>

        <div className="flex flex-col gap-4">
          <div className="relative overflow-hidden rounded-xl border border-border bg-gradient-to-r from-accent via-card to-accent/70 p-6 sm:p-10">
            <div className="relative z-10 grid grid-cols-1 items-center gap-6 md:grid-cols-[1.2fr_0.8fr]">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-primary">
                  Welcome to DBMS Marketplace
                </p>
                <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl lg:text-[42px] lg:leading-tight">
                  Discover. Shop. Enjoy.
                </h1>
                <p className="mt-3 max-w-md text-sm text-muted-foreground sm:text-base">
                  Browse verified Ethiopian businesses, compare listings, and manage your
                  multi-vendor shopping cart.
                </p>
                <div className="mt-6 flex flex-wrap gap-3">
                  <Link to="/shop">
                    <Button size="lg">Browse Products</Button>
                  </Link>
                  {!isAuthenticated && (
                    <Link to="/login">
                      <Button variant="outline" size="lg">
                        Sign in
                      </Button>
                    </Link>
                  )}
                </div>
              </div>
              <div className="hidden items-center justify-center md:flex">
                <div className="flex h-44 w-44 items-center justify-center rounded-3xl border border-primary/20 bg-card/80 shadow-md">
                  <LuPackage className="h-20 w-20 text-primary/80" aria-hidden="true" />
                </div>
              </div>
            </div>
          </div>

          <Card className="grid grid-cols-1 divide-y divide-border sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
            {TRUST_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.title} className="flex items-center gap-3 px-4 py-3.5">
                  <Icon className="h-6 w-6 shrink-0 text-primary" aria-hidden="true" />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-foreground">{item.title}</p>
                    <p className="truncate text-[11px] text-muted-foreground">{item.subtitle}</p>
                  </div>
                </div>
              );
            })}
          </Card>
        </div>
      </div>

      {/* Shop by Category */}
      {topCategories.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-foreground">Shop by Category</h2>
            {selectedCategory && (
              <button
                type="button"
                onClick={() => selectCategory('')}
                className="text-xs font-semibold text-primary hover:underline"
              >
                Clear category filter
              </button>
            )}
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-9">
            {topCategories.slice(0, 9).map((category) => (
              <button
                key={category.id}
                type="button"
                onClick={() => selectCategory(category.id)}
                className="text-left"
              >
                <Card
                  className={`flex h-full flex-col items-center justify-center gap-2 p-3 text-center transition-colors hover:border-primary/40 hover:bg-accent/40 ${
                    selectedCategory === category.id ? 'border-primary bg-accent/50' : ''
                  }`}
                >
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent text-primary">
                    <LuTag className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <span className="line-clamp-2 text-xs font-medium text-foreground">
                    {category.name}
                  </span>
                </Card>
              </button>
            ))}
          </div>
        </section>
      )}

      {/* Product Discovery + Server-side Filters */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              Marketplace Products ({totalCount})
            </h2>
            {search && (
              <p className="text-xs text-muted-foreground">
                Showing results for &ldquo;{search}&rdquo;
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <input
              type="number"
              placeholder="Min price"
              value={minPrice}
              onChange={(e) => setMinPrice(e.target.value)}
              aria-label="Minimum price"
              className="h-9 w-28 rounded-lg border border-input bg-card px-2.5 text-xs text-foreground"
            />
            <input
              type="number"
              placeholder="Max price"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              aria-label="Maximum price"
              className="h-9 w-28 rounded-lg border border-input bg-card px-2.5 text-xs text-foreground"
            />
            <label className="inline-flex items-center gap-1.5 text-xs text-foreground">
              <input
                type="checkbox"
                checked={inStockOnly}
                onChange={(e) => setInStockOnly(e.target.checked)}
              />
              <span>In stock</span>
            </label>
            <select
              aria-label="Sort products"
              value={ordering}
              onChange={(e) => setOrdering(e.target.value)}
              className="h-9 rounded-lg border border-input bg-card px-2.5 text-xs text-foreground"
            >
              <option value="-published_at">Newest</option>
              <option value="price">Price: Low to High</option>
              <option value="-price">Price: High to Low</option>
              <option value="name">Name: A–Z</option>
            </select>
          </div>
        </div>

        {cartFeedback && (
          <Alert variant={cartFeedback.type === 'success' ? 'success' : 'error'}>
            {cartFeedback.text}
          </Alert>
        )}

        {isLoading ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
            {Array.from({ length: 5 }, (_, idx) => (
              <Card key={idx} className="h-64 animate-pulse bg-muted/40 p-4">
                <div className="h-36 rounded-lg bg-muted" />
              </Card>
            ))}
          </div>
        ) : isError ? (
          <Alert variant="error">Could not load marketplace products. Please try again.</Alert>
        ) : products.length === 0 ? (
          <Card className="p-10 text-center">
            <LuPackage className="mx-auto h-10 w-10 text-muted-foreground/50" aria-hidden="true" />
            <p className="mt-3 text-sm font-semibold text-foreground">No products available yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Approved sellers have not published matching products for this filter yet.
            </p>
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
            {products.map((product) => {
              const primaryImage =
                product.images.find((i) => i.is_primary)?.image_url ??
                product.images[0]?.image_url ??
                null;

              return (
                <Card key={product.id} className="flex flex-col justify-between p-4">
                  <div>
                    <Link to={`/products/${product.id}`} className="block">
                      <div className="flex h-40 items-center justify-center overflow-hidden rounded-lg bg-muted/40">
                        {primaryImage ? (
                          <img
                            src={primaryImage}
                            alt={product.name}
                            className="h-full w-full object-cover"
                          />
                        ) : (
                          <LuPackage
                            className="h-10 w-10 text-muted-foreground/50"
                            aria-hidden="true"
                          />
                        )}
                      </div>
                      <h3 className="mt-3 line-clamp-2 text-sm font-semibold text-foreground hover:text-primary">
                        {product.name}
                      </h3>
                    </Link>
                    <p className="mt-0.5 truncate text-xs text-muted-foreground">
                      {product.business_name}
                    </p>
                  </div>

                  <div className="mt-3 flex items-end justify-between gap-2">
                    <div>
                      <p className="text-sm font-bold text-primary">
                        {product.currency} {product.effective_price}
                      </p>
                      {product.discounted_price && (
                        <p className="text-[11px] text-muted-foreground line-through">
                          {product.currency} {product.price}
                        </p>
                      )}
                      <p className="text-[11px] text-muted-foreground">
                        {product.in_stock ? 'In stock' : 'Out of stock'}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={!product.in_stock || adding}
                      onClick={() => handleAddToCart(product.id)}
                      aria-label={`Add ${product.name} to cart`}
                    >
                      <LuShoppingCart className="h-4 w-4" aria-hidden="true" />
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}

        <div className="flex justify-end">
          <Link
            to="/cart"
            className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
          >
            <span>Go to Shopping Cart</span>
            <LuChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </section>
    </div>
  );
}
