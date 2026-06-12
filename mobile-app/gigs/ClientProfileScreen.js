import React, { useEffect, useState } from 'react';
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

export default function ClientProfileScreen({ navigation }) {
  const { token, user } = useAuth();
  const api = createGigsApi(token);
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phone, setPhone] = useState('');
  const [state, setStateVal] = useState('');
  const [about, setAbout] = useState('');
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.getUser();
        const u = res.data || user || {};
        setFirstName(u.first_name || '');
        setLastName(u.last_name || '');
        setPhone(u.phone_number || '');
        setStateVal(u.state || 'Lagos');
        setAbout(u.about || '');
      } catch (e) {
        if (user) {
          setFirstName(user.first_name || '');
          setLastName(user.last_name || '');
        }
      } finally {
        setInitialLoading(false);
      }
    })();
  }, [token]);

  const save = async () => {
    setLoading(true);
    try {
      await api.updateProfile({
        first_name: firstName,
        last_name: lastName,
        phone_number: phone,
        state: state,
        about,
      });
      Alert.alert('Saved', 'Profile updated');
    } catch (e) {
      Alert.alert('Error', 'Could not update profile');
    } finally {
      setLoading(false);
    }
  };

  if (initialLoading) {
    return <View style={styles.center}><ActivityIndicator color={BRAND_BROWN} /></View>;
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.scroll}>
      <TouchableOpacity onPress={() => navigation.goBack()}>
        <Text style={styles.back}>← Back</Text>
      </TouchableOpacity>
      <Text style={styles.title}>My profile</Text>

      <Text style={styles.label}>First name</Text>
      <TextInput style={styles.input} value={firstName} onChangeText={setFirstName} />

      <Text style={styles.label}>Last name</Text>
      <TextInput style={styles.input} value={lastName} onChangeText={setLastName} />

      <Text style={styles.label}>Phone</Text>
      <TextInput style={styles.input} value={phone} onChangeText={setPhone} keyboardType="phone-pad" />

      <Text style={styles.label}>State</Text>
      <View style={styles.pickerWrap}>
        <Picker selectedValue={state} onValueChange={setStateVal}>
          {NIGERIAN_STATES.map((s) => <Picker.Item key={s} label={s} value={s} />)}
        </Picker>
      </View>

      <Text style={styles.label}>About</Text>
      <TextInput style={[styles.input, styles.textArea]} value={about} onChangeText={setAbout} multiline />

      <TouchableOpacity style={styles.saveBtn} onPress={save} disabled={loading}>
        {loading ? <ActivityIndicator color={BRAND_DARK_GREEN} /> : <Text style={styles.saveText}>Save</Text>}
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  scroll: { padding: 20, paddingTop: 56, paddingBottom: 40 },
  back: { color: BRAND_BROWN, fontWeight: '600', marginBottom: 8 },
  title: { fontSize: 22, fontWeight: '800', color: BRAND_DARK_GREEN, marginBottom: 16 },
  label: { fontWeight: '700', color: BRAND_DARK_GREEN, marginTop: 12, marginBottom: 6 },
  input: { backgroundColor: BRAND_WHITE, borderWidth: 1, borderColor: '#ddd', borderRadius: 8, padding: 12 },
  textArea: { minHeight: 80, textAlignVertical: 'top' },
  pickerWrap: { backgroundColor: BRAND_WHITE, borderWidth: 1, borderColor: '#ddd', borderRadius: 8 },
  saveBtn: { backgroundColor: BRAND_YELLOW, padding: 16, borderRadius: 10, alignItems: 'center', marginTop: 24 },
  saveText: { fontWeight: '800', color: BRAND_DARK_GREEN },
});
