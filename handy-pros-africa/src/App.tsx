import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "@/hooks/useAuth";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { AdminRoute } from "@/components/AdminRoute";
import { BottomNav } from "@/components/BottomNav";
import Index from "./pages/Index";
import ExpertsDirectory from "./pages/ExpertsDirectory";
import ExpertProfile from "./pages/ExpertProfile";
import Categories from "./pages/Categories";
import HowItWorks from "./pages/HowItWorks";
import Login from "./pages/Login";
import Register from "./pages/Register";
import ForgotPassword from "./pages/ForgotPassword";
import Dashboard from "./pages/Dashboard";
import JobDetails from "./pages/JobDetails";
import ReviewForm from "./pages/ReviewForm";
import ExpertOnboarding from "./pages/ExpertOnboarding";
import ExpertProfileEditor from "./pages/ExpertProfileEditor";
import Settings from "./pages/Settings";
import Privacy from "./pages/Privacy";
import Terms from "./pages/Terms";
import PaymentCallback from "./pages/PaymentCallback";
import ReleasePayment from "./pages/ReleasePayment";
import PostJob from "./pages/PostJob";
import OpenJobs from "./pages/OpenJobs";
import AdminDashboard from "./pages/AdminDashboard";
import Onboarding from "./pages/Onboarding";
import CustomerProfile from "./pages/CustomerProfile";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter basename={import.meta.env.PROD ? "/artisan" : "/"}>
        <AuthProvider>
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<Index />} />
            <Route path="/onboarding" element={<Onboarding />} />
            <Route path="/experts" element={<ExpertsDirectory />} />
            <Route path="/experts/:id" element={<ExpertProfile />} />
            <Route path="/categories" element={<Categories />} />
            <Route path="/how-it-works" element={<HowItWorks />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/privacy" element={<Privacy />} />
            <Route path="/terms" element={<Terms />} />
            <Route path="/payment-callback" element={<PaymentCallback />} />
            
            {/* Protected Routes */}
            <Route path="/dashboard" element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            } />
            <Route path="/settings" element={
              <ProtectedRoute>
                <Settings />
              </ProtectedRoute>
            } />
            <Route path="/jobs/:id" element={
              <ProtectedRoute>
                <JobDetails />
              </ProtectedRoute>
            } />
            <Route path="/jobs/post" element={
              <ProtectedRoute>
                <PostJob />
              </ProtectedRoute>
            } />
            <Route path="/jobs/open" element={
              <ProtectedRoute>
                <OpenJobs />
              </ProtectedRoute>
            } />
            <Route path="/jobs/:id/release-payment" element={
              <AdminRoute>
                <ReleasePayment />
              </AdminRoute>
            } />
            <Route path="/review/:jobId" element={
              <ProtectedRoute requiredRole="client">
                <ReviewForm />
              </ProtectedRoute>
            } />
            <Route path="/expert/onboarding" element={
              <ProtectedRoute requiredRole="expert">
                <ExpertOnboarding />
              </ProtectedRoute>
            } />
            <Route path="/expert/profile" element={
              <ProtectedRoute>
                <ExpertProfileEditor />
              </ProtectedRoute>
            } />
            <Route path="/profile" element={
              <ProtectedRoute>
                <CustomerProfile />
              </ProtectedRoute>
            } />
            
            {/* Admin Routes */}
            <Route path="/admin" element={
              <AdminRoute>
                <AdminDashboard />
              </AdminRoute>
            } />
            
            {/* ADD ALL CUSTOM ROUTES ABOVE THE CATCH-ALL "*" ROUTE */}
            <Route path="*" element={<NotFound />} />
          </Routes>
          <BottomNav />
        </AuthProvider>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
