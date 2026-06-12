import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAuth } from "@/hooks/useAuth";
import { supabase } from "@/integrations/supabase/client";
import { toast } from "sonner";
import {
  User, MapPin, Phone, Mail, Camera, Save, Loader2,
  CreditCard, Clock, Settings, HelpCircle, LogOut,
  ChevronRight, Shield, Bell, Globe, Lock
} from "lucide-react";

const CustomerProfile = () => {
  const { user, profile, signOut } = useAuth();
  const [loading, setLoading] = useState(false);
  const [fullName, setFullName] = useState(profile?.full_name || "");
  const [phone, setPhone] = useState(profile?.phone || "");
  const [state, setState] = useState(profile?.state || "");
  const [city, setCity] = useState(profile?.city || "");
  const [area, setArea] = useState(profile?.area || "");
  const [jobCount, setJobCount] = useState(0);

  useEffect(() => {
    if (profile) {
      setFullName(profile.full_name || "");
      setPhone(profile.phone || "");
      setState(profile.state || "");
      setCity(profile.city || "");
      setArea(profile.area || "");
    }
  }, [profile]);

  useEffect(() => {
    const fetchJobCount = async () => {
      if (!user) return;
      const { count } = await supabase
        .from("jobs")
        .select("*", { count: "exact", head: true })
        .eq("client_id", user.id);
      setJobCount(count || 0);
    };
    fetchJobCount();
  }, [user]);

  const initials = fullName
    .split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase();

  const handleSave = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const { error } = await supabase
        .from("profiles")
        .update({
          full_name: fullName,
          phone,
          state,
          city,
          area,
        })
        .eq("id", user.id);

      if (error) throw error;
      toast.success("Profile updated successfully");
    } catch (error: any) {
      toast.error(error.message || "Failed to update profile");
    } finally {
      setLoading(false);
    }
  };

  const menuItems = [
    { icon: Settings, label: "Account Settings", href: "/settings", description: "Password, email, security" },
    { icon: Bell, label: "Notifications", href: "/settings", description: "Manage alerts & preferences" },
    { icon: Lock, label: "Privacy", href: "/privacy", description: "Data & privacy controls" },
    { icon: HelpCircle, label: "Help & Support", href: "/how-it-works", description: "FAQs and contact" },
  ];

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header />

      <main className="flex-1 container py-6 pb-24 md:pb-8 max-w-2xl">
        {/* Profile Header */}
        <div className="text-center mb-8">
          <div className="relative inline-block mb-4">
            <Avatar className="h-24 w-24 ring-4 ring-primary/20">
              <AvatarImage src={profile?.avatar_url || ""} alt={fullName} />
              <AvatarFallback className="bg-primary/10 text-primary text-2xl font-bold">
                {initials || "U"}
              </AvatarFallback>
            </Avatar>
            <button className="absolute bottom-0 right-0 h-8 w-8 bg-primary text-primary-foreground rounded-full flex items-center justify-center ring-2 ring-card">
              <Camera className="h-4 w-4" />
            </button>
          </div>
          <h1 className="text-2xl font-bold text-foreground">{fullName || "Your Name"}</h1>
          <p className="text-muted-foreground text-sm">{user?.email}</p>
          <div className="flex justify-center gap-6 mt-4">
            <div className="text-center">
              <p className="text-xl font-bold text-foreground">{jobCount}</p>
              <p className="text-xs text-muted-foreground">Jobs</p>
            </div>
            <Separator orientation="vertical" className="h-10" />
            <div className="text-center">
              <p className="text-xl font-bold text-foreground">
                {profile?.user_type === "expert" ? "Expert" : "Client"}
              </p>
              <p className="text-xs text-muted-foreground">Account</p>
            </div>
          </div>
        </div>

        <Tabs defaultValue="profile" className="space-y-6">
          <TabsList className="w-full grid grid-cols-3">
            <TabsTrigger value="profile">Profile</TabsTrigger>
            <TabsTrigger value="addresses">Addresses</TabsTrigger>
            <TabsTrigger value="more">More</TabsTrigger>
          </TabsList>

          {/* Profile Tab */}
          <TabsContent value="profile" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <User className="h-5 w-5 text-primary" />
                  Personal Information
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="fullName">Full Name</Label>
                  <Input
                    id="fullName"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Enter your full name"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="phone">Phone Number</Label>
                  <Input
                    id="phone"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+234 XXX XXX XXXX"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Email</Label>
                  <Input value={user?.email || ""} disabled className="bg-muted" />
                </div>
                <Button onClick={handleSave} disabled={loading} className="w-full">
                  {loading ? (
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  ) : (
                    <Save className="h-4 w-4 mr-2" />
                  )}
                  Save Changes
                </Button>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Addresses Tab */}
          <TabsContent value="addresses" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <MapPin className="h-5 w-5 text-primary" />
                  Saved Address
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="state">State</Label>
                  <Input
                    id="state"
                    value={state}
                    onChange={(e) => setState(e.target.value)}
                    placeholder="e.g. Lagos"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="city">City</Label>
                    <Input
                      id="city"
                      value={city}
                      onChange={(e) => setCity(e.target.value)}
                      placeholder="e.g. Ikeja"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="area">Area</Label>
                    <Input
                      id="area"
                      value={area}
                      onChange={(e) => setArea(e.target.value)}
                      placeholder="e.g. GRA"
                    />
                  </div>
                </div>
                <Button onClick={handleSave} disabled={loading} className="w-full">
                  {loading ? (
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  ) : (
                    <Save className="h-4 w-4 mr-2" />
                  )}
                  Save Address
                </Button>
              </CardContent>
            </Card>

            {/* Payment Methods Placeholder */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <CreditCard className="h-5 w-5 text-primary" />
                  Payment Methods
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-center py-6">
                  <div className="w-12 h-12 rounded-full bg-muted flex items-center justify-center mx-auto mb-3">
                    <CreditCard className="h-6 w-6 text-muted-foreground" />
                  </div>
                  <p className="text-sm text-muted-foreground mb-1">No payment methods saved</p>
                  <p className="text-xs text-muted-foreground">
                    Payment methods are saved automatically when you make a booking
                  </p>
                </div>
              </CardContent>
            </Card>

            {/* Order History */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <Clock className="h-5 w-5 text-primary" />
                  Order History
                </CardTitle>
              </CardHeader>
              <CardContent>
                {jobCount > 0 ? (
                  <Button variant="outline" className="w-full" asChild>
                    <Link to="/dashboard" className="gap-2">
                      View All Orders
                      <ChevronRight className="h-4 w-4" />
                    </Link>
                  </Button>
                ) : (
                  <div className="text-center py-6">
                    <p className="text-sm text-muted-foreground">No orders yet</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* More Tab */}
          <TabsContent value="more" className="space-y-3">
            {menuItems.map((item) => (
              <Link key={item.label} to={item.href}>
                <Card className="hover:bg-muted/50 transition-colors cursor-pointer">
                  <CardContent className="p-4 flex items-center gap-4">
                    <div className="h-10 w-10 rounded-xl bg-primary/10 flex items-center justify-center flex-shrink-0">
                      <item.icon className="h-5 w-5 text-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-foreground text-sm">{item.label}</p>
                      <p className="text-xs text-muted-foreground">{item.description}</p>
                    </div>
                    <ChevronRight className="h-5 w-5 text-muted-foreground" />
                  </CardContent>
                </Card>
              </Link>
            ))}

            <Separator className="my-4" />

            <Button
              variant="ghost"
              className="w-full justify-start text-destructive hover:text-destructive hover:bg-destructive/10 gap-3 h-12"
              onClick={signOut}
            >
              <LogOut className="h-5 w-5" />
              Sign Out
            </Button>
          </TabsContent>
        </Tabs>
      </main>

      <Footer />
    </div>
  );
};

export default CustomerProfile;
