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
import ExpertCard from '../components/gigs/ExpertCard';
import GigsBottomNav from '../components/gigs/GigsBottomNav';
import { HIRE_CATEGORIES } from '../constants/hireConstants';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

export default function GigsHomeScreen({ navigation }) {
  const { token } = useAuth();
  const api = createGigsApi(token);
  const [experts, setExperts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = async () => {
    try {
      const res = await api.listExperts({ sort: 'rating' });
      setExperts((res.data || []).slice(0, 6));
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(useCallback(() => { load(); }, [token]));

  const onRefresh = () => {
    setRefreshing(true);
    load();
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>SuqSphere Hire</Text>
        <Text style={styles.headerSub}>Find trusted vocational experts near you</Text>
      </View>
      <ScrollView
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={BRAND_YELLOW} />}
        contentContainerStyle={styles.scroll}
      >
        <TouchableOpacity style={styles.searchBar} onPress={() => navigation.navigate('ExpertsDirectory')}>
          <Ionicons name="search" size={20} color="#888" />
          <Text style={styles.searchPlaceholder}>Search plumbers, electricians, mechanics...</Text>
        </TouchableOpacity>

        <View style={styles.quickRow}>
          <TouchableOpacity style={styles.quickBtn} onPress={() => navigation.navigate('Categories')}>
            <Ionicons name="grid" size={22} color={BRAND_BROWN} />
            <Text style={styles.quickLabel}>Categories</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.quickBtn} onPress={() => navigation.navigate('HowItWorks')}>
            <Ionicons name="help-circle" size={22} color={BRAND_BROWN} />
            <Text style={styles.quickLabel}>How it works</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.quickBtn} onPress={() => navigation.navigate('GigsDashboard')}>
            <Ionicons name="briefcase" size={22} color={BRAND_BROWN} />
            <Text style={styles.quickLabel}>My bookings</Text>
          </TouchableOpacity>
        </View>

        <Text style={styles.sectionTitle}>Top rated experts</Text>
        {loading ? (
          <ActivityIndicator color={BRAND_BROWN} style={{ marginTop: 20 }} />
        ) : experts.length === 0 ? (
          <Text style={styles.empty}>No experts yet. Check back soon or become an expert.</Text>
        ) : (
          experts.map((expert) => (
            <ExpertCard
              key={expert.user_id}
              expert={expert}
              onPress={() => navigation.navigate('ExpertProfile', { userId: expert.user_id })}
            />
          ))
        )}

        <TouchableOpacity style={styles.seeAll} onPress={() => navigation.navigate('ExpertsDirectory')}>
          <Text style={styles.seeAllText}>Browse all experts</Text>
          <Ionicons name="arrow-forward" size={16} color={BRAND_BROWN} />
        </TouchableOpacity>

        <Text style={[styles.sectionTitle, { marginTop: 8 }]}>Popular categories</Text>
        <ScrollView horizontal showsHorizontalScrollIndicator={false}>
          {HIRE_CATEGORIES.slice(0, 8).map((cat) => (
            <TouchableOpacity
              key={cat.id}
              style={styles.catChip}
              onPress={() => navigation.navigate('ExpertsDirectory', { categorySlug: cat.id })}
            >
              <Text style={styles.catChipText}>{cat.name}</Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      </ScrollView>
      <GigsBottomNav navigation={navigation} activeRoute="GigsHome" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  header: { backgroundColor: BRAND_DARK_GREEN, paddingTop: 52, paddingBottom: 20, paddingHorizontal: 20 },
  headerTitle: { fontSize: 24, fontWeight: '800', color: BRAND_YELLOW },
  headerSub: { color: '#dfe8d8', marginTop: 4, fontSize: 14 },
  scroll: { padding: 16, paddingBottom: 24 },
  searchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: BRAND_WHITE,
    borderRadius: 10,
    padding: 14,
    gap: 10,
    marginBottom: 16,
  },
  searchPlaceholder: { color: '#999', flex: 1 },
  quickRow: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 20 },
  quickBtn: {
    flex: 1,
    backgroundColor: BRAND_WHITE,
    marginHorizontal: 4,
    borderRadius: 10,
    padding: 12,
    alignItems: 'center',
  },
  quickLabel: { fontSize: 11, marginTop: 6, color: BRAND_DARK_GREEN, fontWeight: '600', textAlign: 'center' },
  sectionTitle: { fontSize: 18, fontWeight: '800', color: BRAND_DARK_GREEN, marginBottom: 10 },
  empty: { color: '#888', fontStyle: 'italic' },
  seeAll: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', marginTop: 8, marginBottom: 16, gap: 6 },
  seeAllText: { color: BRAND_BROWN, fontWeight: '700' },
  catChip: {
    backgroundColor: BRAND_YELLOW,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
    marginRight: 8,
  },
  catChipText: { color: BRAND_DARK_GREEN, fontWeight: '700', fontSize: 12 },
});
