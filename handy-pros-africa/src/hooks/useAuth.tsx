import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from 'react';
import { toast } from 'sonner';
import { suqsphereApi, setToken, getToken, HireProfile, HireExpertProfile } from '@/integrations/suqsphere/client';

export interface SignUpPayload {
  username: string;
  email: string;
  password: string;
  firstName: string;
  lastName: string;
  phoneNumber?: string;
  city: string;
  state: string;
  country?: string;
  profilePic?: File | null;
  userType: 'client' | 'expert';
  skillId?: string;
}

interface AuthContextType {
  user: { id: string; email?: string } | null;
  session: { token: string } | null;
  profile: HireProfile | null;
  expertProfile: HireExpertProfile | null;
  loading: boolean;
  signUp: (data: SignUpPayload) => Promise<{ message: string }>;
  signIn: (usernameOrEmail: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<{ id: string; email?: string } | null>(null);
  const [session, setSession] = useState<{ token: string } | null>(null);
  const [profile, setProfile] = useState<HireProfile | null>(null);
  const [expertProfile, setExpertProfile] = useState<HireExpertProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchProfile = useCallback(async () => {
    try {
      const data = await suqsphereApi.getMe();
      setProfile(data.profile);
      setExpertProfile(data.expert_profile);
      setUser({ id: data.profile.id, email: data.profile.email || undefined });
    } catch (e) {
      console.error('Error fetching profile:', e);
      setProfile(null);
      setExpertProfile(null);
      setUser(null);
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    if (getToken()) await fetchProfile();
  }, [fetchProfile]);

  useEffect(() => {
    const token = getToken();
    if (token) {
      setSession({ token });
      fetchProfile().finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, [fetchProfile]);

  const signUp = async (data: SignUpPayload) => {
    const res = await suqsphereApi.register({
      username: data.username.trim(),
      email: data.email.trim(),
      password: data.password,
      first_name: data.firstName.trim(),
      last_name: data.lastName.trim(),
      phone_number: data.phoneNumber?.trim(),
      city: data.city.trim(),
      state: data.state.trim(),
      country: data.country || 'Nigeria',
      profilePic: data.profilePic,
    });
    if (data.userType === 'expert' && data.skillId) {
      localStorage.setItem('suqsphere_pending_expert_skill', data.skillId);
    }
    return { message: res.message || 'Registration successful! Please verify your email, then sign in.' };
  };

  const signIn = async (usernameOrEmail: string, password: string) => {
    const res = await suqsphereApi.login(usernameOrEmail.trim(), password);
    setToken(res.token);
    setSession({ token: res.token });
    await fetchProfile();
    toast.success('Welcome back!');
  };

  const signOut = async () => {
    setToken(null);
    setSession(null);
    setUser(null);
    setProfile(null);
    setExpertProfile(null);
    toast.success('Signed out successfully');
  };

  return (
    <AuthContext.Provider
      value={{ user, session, profile, expertProfile, loading, signUp, signIn, signOut, refreshProfile }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
