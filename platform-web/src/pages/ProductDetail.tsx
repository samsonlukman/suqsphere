import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { ShoppingCart, Store } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { api } from "@/lib/api/client";
import { useAuth } from "@/hooks/useAuth";
import { mediaUrl, formatPrice } from "@/lib/media";
import type { ProductSummary } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function ProductDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { isAuthenticated } = useAuth();
  const [product, setProduct] = useState<ProductSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    if (!id) return;
    api
      .getProduct(Number(id))
      .then(setProduct)
      .finally(() => setLoading(false));
  }, [id]);

  const addToCart = async () => {
    if (!isAuthenticated) {
      toast.error("Sign in to add to cart");
      return;
    }
    setAdding(true);
    try {
      await api.addToCart(Number(id));
      toast.success("Added to cart!");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Could not add to cart");
    } finally {
      setAdding(false);
    }
  };

  if (loading || !product) {
    return (
      <AppShell>
        <div className="suq-card h-96 animate-pulse" />
      </AppShell>
    );
  }

  const currency = product.currency?.currencyName || "NGN";
  const price = typeof product.price === "string" ? parseFloat(product.price) : product.price;
  const images = product.images || [];

  return (
    <AppShell>
      <div className="suq-card overflow-hidden">
        {images.length > 0 ? (
          <div className={images.length > 1 ? "grid grid-cols-2 gap-0.5" : ""}>
            {images.map((img) => (
              <img key={img.id} src={mediaUrl(img.image)} alt="" className="w-full max-h-80 object-cover" />
            ))}
          </div>
        ) : (
          <div className="h-64 bg-suq-green/5 flex items-center justify-center suq-muted-text">No image</div>
        )}

        <div className="p-6 space-y-4">
          <div>
            <h1 className="suq-page-title">{product.title}</h1>
            <p className="suq-page-title mt-2">{formatPrice(price, currency)}</p>
            {product.state && <p className="text-sm suq-muted-text mt-1">Ships from {product.state}</p>}
          </div>

          {product.description && (
            <p className="text-suq-foreground/80 leading-relaxed whitespace-pre-wrap">{product.description}</p>
          )}

          {product.seller_id && (
            <Link
              to={`/profile/${product.seller_id}`}
              className="flex items-center gap-3 p-3 rounded-xl border border-suq-green/10 dark:border-suq-green/40 hover:bg-suq-yellow/10"
            >
              <img
                src={mediaUrl(product.seller_profile_pics)}
                alt=""
                className="h-10 w-10 rounded-full object-cover"
              />
              <div>
                <p className="font-medium text-suq-foreground">{product.seller_username || "Seller"}</p>
                <p className="text-xs suq-muted-text flex items-center gap-1">
                  <Store className="h-3 w-3" /> View seller profile
                </p>
              </div>
            </Link>
          )}

          <div className="flex gap-3 pt-2">
            <Button
              onClick={addToCart}
              disabled={adding}
              className="flex-1 suq-btn-primary h-12 gap-2"
            >
              <ShoppingCart className="h-5 w-5" />
              {adding ? "Adding…" : "Add to cart"}
            </Button>
            <Link to="/market/cart" className="flex-1">
              <Button variant="outline" className="w-full h-12 border-suq-green text-suq-foreground">
                View cart
              </Button>
            </Link>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
