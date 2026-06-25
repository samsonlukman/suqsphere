import { Link } from "react-router-dom";
import { mediaUrl, formatPrice } from "@/lib/media";
import type { ProductSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

interface ProductCardProps {
  product: ProductSummary;
  variant?: "grid" | "featured";
  showSeller?: boolean;
}

export function ProductCard({ product, variant = "grid", showSeller }: ProductCardProps) {
  const image = product.images?.[0]?.image;
  const currency = product.currency?.currencyName || "NGN";
  const price = typeof product.price === "string" ? parseFloat(product.price) : product.price;

  if (variant === "featured") {
    return (
      <Link
        to={`/market/product/${product.id}`}
        className="block w-52 shrink-0 suq-card overflow-hidden hover:shadow-md transition-shadow"
      >
        <div className="aspect-[4/3] bg-suq-green/5">
          {image ? (
            <img src={mediaUrl(image)} alt="" className="w-full h-full object-cover" />
          ) : (
            <div className="w-full h-full flex items-center justify-center text-suq-foreground/30 text-sm">No image</div>
          )}
        </div>
        <div className="p-3">
          <p className="font-medium text-suq-foreground text-sm truncate">{product.title}</p>
          <p className="text-suq-foreground font-bold mt-1">{formatPrice(price, currency)}</p>
        </div>
      </Link>
    );
  }

  return (
    <Link
      to={`/market/product/${product.id}`}
      className="group suq-card overflow-hidden hover:shadow-md hover:border-suq-green/25 transition-all"
    >
      <div className="aspect-square bg-suq-green/5 relative">
        {image ? (
          <img src={mediaUrl(image)} alt="" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-suq-foreground/30">No image</div>
        )}
        {showSeller && product.seller_profile_pics && (
          <img
            src={mediaUrl(product.seller_profile_pics)}
            alt=""
            className="absolute bottom-2 right-2 h-8 w-8 rounded-full border-2 border-white object-cover"
          />
        )}
      </div>
      <div className="p-3">
        <p className="font-medium text-suq-foreground text-sm line-clamp-2">{product.title}</p>
        <p className="text-suq-foreground font-bold mt-1 text-sm">{formatPrice(price, currency)}</p>
        {product.state && <p className="text-xs suq-muted-text mt-0.5">{product.state}</p>}
      </div>
    </Link>
  );
}

export function ProductGrid({ products, showSeller }: { products: ProductSummary[]; showSeller?: boolean }) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 sm:gap-4">
      {products.map((p) => (
        <ProductCard key={p.id} product={p} showSeller={showSeller} />
      ))}
    </div>
  );
}
