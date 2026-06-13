import React, { useCallback, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TextInput,
  TouchableOpacity,
  Modal,
  ScrollView,
  ActivityIndicator,
  Switch,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Picker } from '@react-native-picker/picker';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from '../services/api/gigsApi';
import ExpertCard from '../components/gigs/ExpertCard';
import GigsBottomNav from '../components/gigs/GigsBottomNav';
import { NIGERIAN_STATES } from '../constants/hireConstants';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

export default function ExpertsDirectoryScreen({ navigation, route }) {
  const { token } = useAuth();
  const api = createGigsApi(token);
  const [experts, setExperts] = useState([]);
  const [skills, setSkills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [skillId, setSkillId] = useState('');
  const [state, setState] = useState('all');
  const [sort, setSort] = useState('rating');
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [availableOnly, setAvailableOnly] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);

  const loadSkills = async () => {
    try {
      const res = await api.listSkills();
      setSkills(res.data || []);
      const slug = route.params?.categorySlug;
      if (slug) {
        const match = (res.data || []).find((s) => s.slug === slug);
        if (match) setSkillId(String(match.id));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const loadExperts = async () => {
    setLoading(true);
    try {
      const params = { sort, search: search || undefined };
      if (skillId) params.skill = skillId;
      if (state !== 'all') params.state = state;
      if (verifiedOnly) params.verified = true;
      if (availableOnly) params.available = true;
      const res = await api.listExperts(params);
      setExperts(res.data || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useFocusEffect(useCallback(() => {
    loadSkills();
    loadExperts();
  }, [token, skillId, state, sort, verifiedOnly, availableOnly]));

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()} style={styles.back}>
          <Ionicons name="arrow-back" size={22} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Find Experts</Text>
        <TouchableOpacity onPress={() => setFiltersOpen(true)}>
          <Ionicons name="options" size={22} color={BRAND_YELLOW} />
        </TouchableOpacity>
      </View>

      <View style={styles.searchRow}>
        <Ionicons name="search" size={18} color="#888" />
        <TextInput
          style={styles.searchInput}
          placeholder="Search by name or skill..."
          value={search}
          onChangeText={setSearch}
          onSubmitEditing={loadExperts}
          returnKeyType="search"
        />
      </View>

      {loading ? (
        <ActivityIndicator style={{ marginTop: 40 }} color={BRAND_BROWN} />
      ) : (
        <FlatList
          data={experts}
          keyExtractor={(item) => String(item.user_id)}
          contentContainerStyle={styles.list}
          ListEmptyComponent={<Text style={styles.empty}>No experts match your filters.</Text>}
          renderItem={({ item }) => (
            <ExpertCard
              expert={item}
              onPress={() => navigation.navigate('ExpertProfile', { userId: item.user_id })}
            />
          )}
        />
      )}

      <GigsBottomNav navigation={navigation} activeRoute="ExpertsDirectory" />

      <Modal visible={filtersOpen} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={styles.modalSheet}>
            <Text style={styles.modalTitle}>Filters</Text>
            <ScrollView>
              <Text style={styles.label}>Category</Text>
              <View style={styles.pickerWrap}>
                <Picker selectedValue={skillId} onValueChange={setSkillId}>
                  <Picker.Item label="All categories" value="" />
                  {skills.map((s) => <Picker.Item key={s.id} label={s.name} value={String(s.id)} />)}
                </Picker>
              </View>
              <Text style={styles.label}>State</Text>
              <View style={styles.pickerWrap}>
                <Picker selectedValue={state} onValueChange={setState}>
                  <Picker.Item label="All states" value="all" />
                  {NIGERIAN_STATES.map((s) => <Picker.Item key={s} label={s} value={s} />)}
                </Picker>
              </View>
              <Text style={styles.label}>Sort by</Text>
              <View style={styles.pickerWrap}>
                <Picker selectedValue={sort} onValueChange={setSort}>
                  <Picker.Item label="Rating" value="rating" />
                  <Picker.Item label="Reviews" value="reviews" />
                  <Picker.Item label="Experience" value="experience" />
                  <Picker.Item label="Price: Low" value="price_low" />
                  <Picker.Item label="Price: High" value="price_high" />
                </Picker>
              </View>
              <View style={styles.switchRow}>
                <Text>Verified only</Text>
                <Switch value={verifiedOnly} onValueChange={setVerifiedOnly} />
              </View>
              <View style={styles.switchRow}>
                <Text>Available only</Text>
                <Switch value={availableOnly} onValueChange={setAvailableOnly} />
              </View>
            </ScrollView>
            <TouchableOpacity
              style={styles.applyBtn}
              onPress={() => { setFiltersOpen(false); loadExperts(); }}
            >
              <Text style={styles.applyText}>Apply filters</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: BRAND_DARK_GREEN,
    paddingTop: 52,
    paddingBottom: 14,
    paddingHorizontal: 16,
  },
  back: { padding: 4 },
  headerTitle: { fontSize: 18, fontWeight: '800', color: BRAND_YELLOW },
  searchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: BRAND_WHITE,
    margin: 12,
    borderRadius: 10,
    paddingHorizontal: 12,
    gap: 8,
  },
  searchInput: { flex: 1, paddingVertical: 12 },
  list: { paddingHorizontal: 12, paddingBottom: 80 },
  empty: { textAlign: 'center', color: '#888', marginTop: 40 },
  modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.4)', justifyContent: 'flex-end' },
  modalSheet: { backgroundColor: BRAND_WHITE, borderTopLeftRadius: 16, borderTopRightRadius: 16, padding: 20, maxHeight: '80%' },
  modalTitle: { fontSize: 18, fontWeight: '800', color: BRAND_DARK_GREEN, marginBottom: 12 },
  label: { fontWeight: '600', color: BRAND_DARK_GREEN, marginTop: 8 },
  pickerWrap: { borderWidth: 1, borderColor: '#ddd', borderRadius: 8, marginTop: 4 },
  switchRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 },
  applyBtn: { backgroundColor: BRAND_YELLOW, padding: 14, borderRadius: 8, alignItems: 'center', marginTop: 16 },
  applyText: { fontWeight: '800', color: BRAND_DARK_GREEN },
});
