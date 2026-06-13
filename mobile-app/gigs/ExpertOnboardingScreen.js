import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { Picker } from '@react-native-picker/picker';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from '../services/api/gigsApi';
import { NIGERIAN_STATES } from '../constants/hireConstants';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

export default function ExpertOnboardingScreen({ navigation }) {
  const { token } = useAuth();
  const api = createGigsApi(token);
  const [skills, setSkills] = useState([]);
  const [skillIds, setSkillIds] = useState([]);
  const [bio, setBio] = useState('');
  const [state, setState] = useState('Lagos');
  const [city, setCity] = useState('');
  const [phone, setPhone] = useState('');
  const [hourlyRate, setHourlyRate] = useState('');
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [skillsRes, artisanRes, serviceRes] = await Promise.all([
          api.listSkills(),
          api.getArtisanProfile(),
          api.getServiceProfile().catch(() => ({ data: {} })),
        ]);
        setSkills(skillsRes.data || []);
        const ap = artisanRes.data || {};
        setBio(ap.skills_description || serviceRes.data?.bio || '');
        setState(ap.state || 'Lagos');
        setCity(ap.city || '');
        setPhone(ap.phone || '');
        setSkillIds((ap.skills || []).map((s) => s.id));
        if (serviceRes.data?.hourly_rate) setHourlyRate(String(serviceRes.data.hourly_rate));
      } catch (e) {
        console.error(e);
      } finally {
        setInitialLoading(false);
      }
    })();
  }, [token]);

  const toggleSkill = (id) => {
    setSkillIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const save = async () => {
    if (!skillIds.length || !bio.trim()) {
      Alert.alert('Required', 'Select at least one skill and add a bio.');
      return;
    }
    setLoading(true);
    try {
      await api.updateArtisanProfile({
        state,
        city,
        phone,
        skills_description: bio.trim(),
        skill_ids: skillIds,
        is_active: true,
        country: 'Nigeria',
      });
      await api.updateServiceProfile({
        bio: bio.trim(),
        availability: 'available',
        hourly_rate: hourlyRate ? parseFloat(hourlyRate) : null,
      });
      Alert.alert('Success', 'Your expert profile is ready!', [
        { text: 'OK', onPress: () => navigation.replace('ExpertProfileEditor') },
      ]);
    } catch (e) {
      Alert.alert('Error', e.response?.data?.detail || 'Could not save profile');
    } finally {
      setLoading(false);
    }
  };

  if (initialLoading) {
    return <View style={styles.center}><ActivityIndicator color={BRAND_BROWN} /></View>;
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.scroll}>
      <Text style={styles.title}>Expert onboarding</Text>
      <Text style={styles.sub}>Tell clients about your skills and service area</Text>

      <Text style={styles.label}>Skills *</Text>
      <View style={styles.chips}>
        {skills.map((s) => (
          <TouchableOpacity
            key={s.id}
            style={[styles.chip, skillIds.includes(s.id) && styles.chipActive]}
            onPress={() => toggleSkill(s.id)}
          >
            <Text style={[styles.chipText, skillIds.includes(s.id) && styles.chipTextActive]}>{s.name}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={styles.label}>Bio *</Text>
      <TextInput style={[styles.input, styles.textArea]} value={bio} onChangeText={setBio} multiline numberOfLines={5} placeholder="Describe your experience..." />

      <Text style={styles.label}>State</Text>
      <View style={styles.pickerWrap}>
        <Picker selectedValue={state} onValueChange={setState}>
          {NIGERIAN_STATES.map((s) => <Picker.Item key={s} label={s} value={s} />)}
        </Picker>
      </View>

      <Text style={styles.label}>City</Text>
      <TextInput style={styles.input} value={city} onChangeText={setCity} />

      <Text style={styles.label}>Phone</Text>
      <TextInput style={styles.input} value={phone} onChangeText={setPhone} keyboardType="phone-pad" />

      <Text style={styles.label}>Hourly rate (₦)</Text>
      <TextInput style={styles.input} value={hourlyRate} onChangeText={setHourlyRate} keyboardType="numeric" />

      <TouchableOpacity style={styles.saveBtn} onPress={save} disabled={loading}>
        {loading ? <ActivityIndicator color={BRAND_DARK_GREEN} /> : <Text style={styles.saveText}>Complete setup</Text>}
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  scroll: { padding: 20, paddingTop: 56, paddingBottom: 40 },
  title: { fontSize: 24, fontWeight: '800', color: BRAND_DARK_GREEN },
  sub: { color: '#666', marginBottom: 20 },
  label: { fontWeight: '700', color: BRAND_DARK_GREEN, marginTop: 12, marginBottom: 6 },
  input: { backgroundColor: BRAND_WHITE, borderWidth: 1, borderColor: '#ddd', borderRadius: 8, padding: 12 },
  textArea: { minHeight: 100, textAlignVertical: 'top' },
  pickerWrap: { backgroundColor: BRAND_WHITE, borderWidth: 1, borderColor: '#ddd', borderRadius: 8 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: { paddingHorizontal: 12, paddingVertical: 8, borderRadius: 20, backgroundColor: BRAND_WHITE, borderWidth: 1, borderColor: '#ccc' },
  chipActive: { backgroundColor: BRAND_YELLOW, borderColor: BRAND_BROWN },
  chipText: { fontSize: 12, color: '#444' },
  chipTextActive: { fontWeight: '700', color: BRAND_DARK_GREEN },
  saveBtn: { backgroundColor: BRAND_YELLOW, padding: 16, borderRadius: 10, alignItems: 'center', marginTop: 24 },
  saveText: { fontWeight: '800', color: BRAND_DARK_GREEN },
});
