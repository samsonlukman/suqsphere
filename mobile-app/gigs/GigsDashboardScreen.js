import React, { useCallback, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  ActivityIndicator,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from '../services/api/gigsApi';
import GigsBottomNav from '../components/gigs/GigsBottomNav';
import { HIRE_STATUS_LABELS } from '../constants/hireConstants';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

export default function GigsDashboardScreen({ navigation }) {
  const { token, user } = useAuth();
  const api = createGigsApi(token);
  const [tab, setTab] = useState('client');
  const [clientGigs, setClientGigs] = useState([]);
  const [expertGigs, setExpertGigs] = useState([]);
  const [hasArtisanProfile, setHasArtisanProfile] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try {
      const [clientRes, expertRes, profileRes] = await Promise.all([
        api.listMyGigs('client'),
        api.listMyGigs('expert'),
        api.getArtisanProfile().catch(() => ({ data: null })),
      ]);
      setClientGigs(clientRes.data || []);
      setExpertGigs(expertRes.data || []);
      const skills = profileRes.data?.skills || [];
      setHasArtisanProfile(skills.length > 0 || !!profileRes.data?.skills_description);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(useCallback(() => { load(); }, [token]));

  const gigs = tab === 'client' ? clientGigs : expertGigs;
  const active = gigs.filter((g) => ['open', 'in_progress'].includes(g.status));
  const completed = gigs.filter((g) => ['completed', 'completed_pending_admin'].includes(g.status));

  const JobCard = ({ gig }) => (
    <TouchableOpacity
      style={styles.jobCard}
      onPress={() => navigation.navigate('GigJobDetail', { gigId: gig.id })}
    >
      <Text style={styles.jobTitle}>{gig.title}</Text>
      <Text style={styles.jobStatus}>{HIRE_STATUS_LABELS[gig.hire_status] || gig.status_display}</Text>
      <Text style={styles.jobBudget}>₦{Number(gig.budget).toLocaleString()}</Text>
    </TouchableOpacity>
  );

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>My Bookings</Text>
        <TouchableOpacity onPress={() => navigation.navigate('ExpertOnboarding')}>
          <Ionicons name="person-add" size={22} color={BRAND_YELLOW} />
        </TouchableOpacity>
      </View>

      <View style={styles.tabs}>
        <TouchableOpacity style={[styles.tab, tab === 'client' && styles.tabActive]} onPress={() => setTab('client')}>
          <Text style={[styles.tabText, tab === 'client' && styles.tabTextActive]}>As Client</Text>
        </TouchableOpacity>
        <TouchableOpacity style={[styles.tab, tab === 'expert' && styles.tabActive]} onPress={() => setTab('expert')}>
          <Text style={[styles.tabText, tab === 'expert' && styles.tabTextActive]}>As Expert</Text>
        </TouchableOpacity>
      </View>

      {loading ? (
        <ActivityIndicator style={{ marginTop: 40 }} color={BRAND_BROWN} />
      ) : (
        <ScrollView
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          contentContainerStyle={styles.scroll}
        >
          {tab === 'expert' && !hasArtisanProfile && (
            <TouchableOpacity style={styles.cta} onPress={() => navigation.navigate('ExpertOnboarding')}>
              <Text style={styles.ctaTitle}>Become an expert</Text>
              <Text style={styles.ctaSub}>Set up your profile to receive bookings</Text>
            </TouchableOpacity>
          )}

          <Text style={styles.section}>Active ({active.length})</Text>
          {active.length === 0 ? (
            <Text style={styles.empty}>No active bookings</Text>
          ) : (
            active.map((g) => <JobCard key={g.id} gig={g} />)
          )}

          <Text style={styles.section}>Completed ({completed.length})</Text>
          {completed.length === 0 ? (
            <Text style={styles.empty}>No completed bookings yet</Text>
          ) : (
            completed.map((g) => <JobCard key={g.id} gig={g} />)
          )}

          {tab === 'client' && (
            <>
              <TouchableOpacity style={styles.browseBtn} onPress={() => navigation.navigate('ExpertsDirectory')}>
                <Text style={styles.browseText}>Find an expert</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.legacyBtn} onPress={() => navigation.navigate('GigsList')}>
                <Text style={styles.legacyText}>Browse open service requests (legacy)</Text>
              </TouchableOpacity>
            </>
          )}
        </ScrollView>
      )}
      <GigsBottomNav navigation={navigation} activeRoute="GigsDashboard" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: BRAND_DARK_GREEN,
    paddingTop: 52,
    paddingBottom: 14,
    paddingHorizontal: 16,
  },
  headerTitle: { fontSize: 20, fontWeight: '800', color: BRAND_YELLOW },
  tabs: { flexDirection: 'row', backgroundColor: BRAND_WHITE, padding: 8, gap: 8 },
  tab: { flex: 1, paddingVertical: 10, alignItems: 'center', borderRadius: 8 },
  tabActive: { backgroundColor: BRAND_YELLOW },
  tabText: { fontWeight: '600', color: '#666' },
  tabTextActive: { color: BRAND_DARK_GREEN, fontWeight: '800' },
  scroll: { padding: 16, paddingBottom: 80 },
  section: { fontSize: 16, fontWeight: '800', color: BRAND_DARK_GREEN, marginTop: 12, marginBottom: 8 },
  empty: { color: '#888', fontStyle: 'italic', marginBottom: 8 },
  jobCard: { backgroundColor: BRAND_WHITE, borderRadius: 10, padding: 14, marginBottom: 8, borderLeftWidth: 4, borderLeftColor: BRAND_BROWN },
  jobTitle: { fontWeight: '700', color: BRAND_DARK_GREEN, fontSize: 15 },
  jobStatus: { color: BRAND_BROWN, marginTop: 4, fontSize: 12, fontWeight: '600' },
  jobBudget: { marginTop: 4, fontWeight: '800', color: BRAND_DARK_GREEN },
  cta: { backgroundColor: BRAND_YELLOW, borderRadius: 10, padding: 16, marginBottom: 16 },
  ctaTitle: { fontWeight: '800', color: BRAND_DARK_GREEN, fontSize: 16 },
  ctaSub: { color: BRAND_DARK_GREEN, marginTop: 4 },
  browseBtn: { marginTop: 16, backgroundColor: BRAND_DARK_GREEN, padding: 14, borderRadius: 10, alignItems: 'center' },
  browseText: { color: BRAND_YELLOW, fontWeight: '800' },
  legacyBtn: { marginTop: 10, alignItems: 'center', padding: 10 },
  legacyText: { color: BRAND_BROWN, fontSize: 12, textDecorationLine: 'underline' },
});
