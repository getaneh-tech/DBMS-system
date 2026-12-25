import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { LuArrowLeft, LuHeart, LuPackage, LuShoppingCart, LuStar, LuStore } from 'react-icons/lu';
import {
  useAddFavoriteMutation,
  useCreateProductReviewMutation,
  useGetProductReviewsQuery,
} from '@/api/engagementApi';
import { useAddToCartMutation, useGetMarketplaceProductQuery } from '@/api/marketplaceApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { useAuth } from '@/hooks/useAuth';
import { extractApiErrorMessage } from '@/utils/errors';

export function ProductDetailPage() {
  const { id = '' } = useParams();
  const { isAuthenticated } = useAuth();
  const { data, isLoading, isError } = useGetMarketplaceProductQuery(id, { skip: !id });
  const { data: reviewsResp } = useGetProductReviewsQuery(id, { skip: !id });
  const [addToCart, { isLoading: adding }] = useAddToCartMutation();
  const [addFavorite, { isLoading: savingFav }] = useAddFavoriteMutation();
  const [createReview, { isLoading: reviewing }] = useCreateProductReviewMutation();
  const [quantity, setQuantity] = useState(1);
  const [rating, setRating] = useState(5);
  const [reviewTitle, setReviewTitle] = useState('');
  const [reviewComment, setReviewComment] = useState('');
  const [reviewFeedback, setReviewFeedback] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Loading product details...</p>;
  }

  if (isError || !data?.data) {
    return (
      <Card className="p-8 text-center">
        <p className="text-base font-semibold text-foreground">Product unavailable</p>
        <p className="mt-1 text-xs text-muted-foreground">
          This listing may have been unpublished or removed.
        </p>
        <Link to="/" className="mt-4 inline-block">
          <Button variant="outline">Back to Marketplace</Button>
        </Link>
      </Card>
    );
  }

  const product = data.data;
  const primaryImg =
    product.images.find((i) => i.is_primary)?.image_url ??
    product.images[0]?.image_url ??
    null;

  const handleAdd = async () => {
    setFeedback(null);
    try {
      await addToCart({ product_id: product.id, quantity }).unwrap();
      setFeedback({ type: 'success', text: 'Added to your shopping cart.' });
    } catch (err) {
      setFeedback({ type: 'error', text: extractApiErrorMessage(err, 'Could not add to cart.') });
    }
  };

  return (
    <div className="space-y-6">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:text-primary"
      >
        <LuArrowLeft className="h-4 w-4" aria-hidden="true" />
        <span>Back to Marketplace</span>
      </Link>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <Card className="flex min-h-[340px] items-center justify-center overflow-hidden p-4">
          {primaryImg ? (
            <img
              src={primaryImg}
              alt={product.name}
              className="max-h-96 w-full rounded-lg object-contain"
            />
          ) : (
            <LuPackage className="h-20 w-20 text-muted-foreground/40" aria-hidden="true" />
          )}
        </Card>

        <Card className="space-y-5 p-6 sm:p-8">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-primary">
              {product.category_name}
            </p>
            <h1 className="mt-1 text-2xl font-bold text-foreground sm:text-3xl">
              {product.name}
            </h1>
            <p className="mt-2 inline-flex items-center gap-1.5 text-sm text-muted-foreground">
              <LuStore className="h-4 w-4 text-primary" aria-hidden="true" />
              <span>
                Sold by <strong className="text-foreground">{product.business_name}</strong>
                {product.business_city ? ` · ${product.business_city}` : ''}
              </span>
            </p>
          </div>

          <div className="border-y border-border py-4">
            <div className="flex items-baseline gap-3">
              <span className="text-3xl font-extrabold text-primary">
                {product.currency} {product.effective_price}
              </span>
              {product.discounted_price && (
                <span className="text-base text-muted-foreground line-through">
                  {product.currency} {product.price}
                </span>
              )}
            </div>
            <p className="mt-1 text-xs text-muted-foreground">
              {product.in_stock
                ? product.is_tracked
                  ? `${product.stock_quantity} unit(s) available`
                  : 'Available (made to order)'
                : 'Currently out of stock'}
            </p>
          </div>

          {product.description && (
            <p className="whitespace-pre-line text-sm text-foreground/85">{product.description}</p>
          )}

          {feedback && (
            <Alert variant={feedback.type === 'success' ? 'success' : 'error'}>
              {feedback.text}
            </Alert>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <input
              type="number"
              min={product.min_order_quantity}
              max={product.is_tracked ? product.stock_quantity : undefined}
              value={quantity}
              onChange={(e) => setQuantity(Math.max(1, Number(e.target.value) || 1))}
              aria-label="Quantity"
              className="h-10 w-24 rounded-lg border border-input bg-card px-3 text-sm text-foreground"
            />
            <Button
              size="lg"
              disabled={!product.in_stock}
              isLoading={adding}
              onClick={handleAdd}
              className="flex-1 sm:flex-none"
            >
              <LuShoppingCart className="h-4 w-4" aria-hidden="true" />
              <span>Add to Cart</span>
            </Button>
            <Link to="/cart">
              <Button variant="outline" size="lg">
                View Cart
              </Button>
            </Link>
            {isAuthenticated && (
              <Button
                variant="outline"
                size="lg"
                isLoading={savingFav}
                onClick={async () => {
                  try {
                    await addFavorite(product.id).unwrap();
                    setFeedback({ type: 'success', text: 'Saved to favorites.' });
                  } catch (err) {
                    setFeedback({
                      type: 'error',
                      text: extractApiErrorMessage(err, 'Unable to save to favorites.'),
                    });
                  }
                }}
              >
                <LuHeart className="h-4 w-4" aria-hidden="true" />
                <span>Save</span>
              </Button>
            )}
          </div>
        </Card>
      </div>

      {/* Customer Reviews */}
      <Card className="p-6">
        <h2 className="text-lg font-bold text-foreground">Customer Reviews</h2>
        {isAuthenticated && (
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setReviewFeedback(null);
              try {
                await createReview({
                  productId: product.id,
                  rating,
                  title: reviewTitle.trim(),
                  comment: reviewComment.trim(),
                }).unwrap();
                setReviewTitle('');
                setReviewComment('');
                setReviewFeedback('Thank you! Your verified review has been published.');
              } catch (err) {
                setReviewFeedback(
                  extractApiErrorMessage(err, 'Only verified buyers can submit a review.'),
                );
              }
            }}
            className="mt-4 space-y-3 rounded-lg border border-border bg-muted/30 p-4"
          >
            <div className="flex flex-wrap items-center gap-3">
              <label className="text-xs font-semibold text-foreground">
                Rating:
                <select
                  value={rating}
                  onChange={(e) => setRating(Number(e.target.value))}
                  className="ml-2 rounded border border-input bg-card px-2 py-1 text-xs"
                >
                  {[5, 4, 3, 2, 1].map((n) => (
                    <option key={n} value={n}>
                      {n} Star{n > 1 ? 's' : ''}
                    </option>
                  ))}
                </select>
              </label>
              <input
                type="text"
                value={reviewTitle}
                onChange={(e) => setReviewTitle(e.target.value)}
                placeholder="Review headline (optional)"
                className="flex-1 rounded border border-input bg-card px-3 py-1.5 text-xs"
              />
            </div>
            <textarea
              rows={2}
              value={reviewComment}
              onChange={(e) => setReviewComment(e.target.value)}
              placeholder="Share your experience with this product..."
              className="w-full rounded border border-input bg-card px-3 py-2 text-xs"
            />
            {reviewFeedback && <p className="text-xs text-primary">{reviewFeedback}</p>}
            <Button type="submit" size="sm" isLoading={reviewing}>
              Submit Review
            </Button>
          </form>
        )}

        <div className="mt-4 space-y-3">
          {(reviewsResp?.data ?? []).length === 0 ? (
            <p className="text-xs text-muted-foreground">No reviews yet for this product.</p>
          ) : (
            (reviewsResp?.data ?? []).map((rev) => (
              <div key={rev.id} className="border-t border-border pt-3 text-sm">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-foreground">
                    {rev.reviewer_name}{' '}
                    {rev.is_verified_purchase && (
                      <span className="ml-1 rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                        Verified Purchase
                      </span>
                    )}
                  </span>
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-600">
                    <LuStar className="h-3.5 w-3.5" /> {rev.rating}/5
                  </span>
                </div>
                {rev.title && <p className="mt-1 font-medium text-foreground">{rev.title}</p>}
                {rev.comment && <p className="mt-0.5 text-xs text-muted-foreground">{rev.comment}</p>}
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
