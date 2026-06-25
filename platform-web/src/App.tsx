import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/sonner";
import { AuthProvider } from "@/hooks/useAuth";
import HomePage from "@/pages/Home";
import PostDetailPage from "@/pages/PostDetail";
import ProfilePage from "@/pages/Profile";
import LoginPage from "@/pages/Login";
import RegisterPage from "@/pages/Register";
import MarketPage from "@/pages/Market";
import ProductDetailPage from "@/pages/ProductDetail";
import CartPage from "@/pages/Cart";
import CheckoutPage from "@/pages/Checkout";
import { MySuqPage, MyOrdersPage, MySalesPage, MyListingsPage } from "@/pages/MySuq";
import AddProductPage from "@/pages/AddProduct";
import GigsPage from "@/pages/Gigs";
import GigDetailPage, { MyGigsPage } from "@/pages/GigDetail";
import CreateGigPage from "@/pages/CreateGig";
import MessagesPage from "@/pages/Messages";
import SearchPage from "@/pages/Search";
import NotificationsPage from "@/pages/Notifications";
import SettingsPage from "@/pages/Settings";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30_000, retry: 1 },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter basename={import.meta.env.PROD ? "/app" : "/"}>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/post/:id" element={<PostDetailPage />} />
            <Route path="/profile/:id" element={<ProfilePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/market" element={<MarketPage />} />
            <Route path="/market/product/:id" element={<ProductDetailPage />} />
            <Route path="/market/cart" element={<CartPage />} />
            <Route path="/market/checkout" element={<CheckoutPage />} />
            <Route path="/market/my-suq" element={<MySuqPage />} />
            <Route path="/market/orders" element={<MyOrdersPage />} />
            <Route path="/market/sales" element={<MySalesPage />} />
            <Route path="/market/listings" element={<MyListingsPage />} />
            <Route path="/market/sell" element={<AddProductPage />} />
            <Route path="/gigs" element={<GigsPage />} />
            <Route path="/gigs/create" element={<CreateGigPage />} />
            <Route path="/gigs/mine" element={<MyGigsPage />} />
            <Route path="/gigs/:id" element={<GigDetailPage />} />
            <Route path="/messages" element={<MessagesPage />} />
            <Route path="/search" element={<SearchPage />} />
            <Route path="/notifications" element={<NotificationsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
        <Toaster position="top-center" richColors />
      </AuthProvider>
    </QueryClientProvider>
  );
}
