import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  ScrollView,
} from 'react-native';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from '../services/api/gigsApi';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

export default function ReleasePaymentScreen({ navigation, route }) {
  const { gigId } = route.params;
  const { token } = useAuth();
  const api = createGigsApi(token);
  const [gig, setGig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [releasing, setReleasing] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.getGig(gigId);
        setGig(res.data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    })();
  }, [gigId, token]);

  const release = async () => {
    Alert.alert(
      'Release payment',
      'Confirm the job is complete and release funds to the expert?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Release',
          onPress: async () => {
            setReleasing(true);
            try {
              await api.completeGig(gigId);
              Alert.alert('Success', 'Payment release requested. The expert will be paid after admin review.', [
                { text: 'OK', onPress: () => navigation.navigate('ReviewForm', { gigId, reviewedUserId: gig?.selected_freelancer?.id }) },
              ]);
            } catch (e) {
              Alert.alert('Error', e.response?.data?.error || 'Release failed');
            } finally {
              setReleasing(false);
            }
          },
        },
      ]
    );
  };

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={BRAND_BROWN} /></View>;
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.scroll}>
      <Text style={styles.title}>Release payment</Text>
      <View style={styles.card}>
        <Text style={styles.jobTitle}>{gig?.title}</Text>
        <Text style={styles.amount}>₦{Number(gig?.budget || 0).toLocaleString()}</Text>
        <Text style={styles.hint}>
          Funds held in escrow will be released to {gig?.selected_freelancer?.username || 'the expert'} after you confirm completion.
        </Text>
      </View>
      <TouchableOpacity style={styles.btn} onPress={release} disabled={releasing}>
        {releasing ? <ActivityIndicator color={BRAND_DARK_GREEN} /> : <Text style={styles.btnText}>Confirm & release</Text>}
      </TouchableOpacity>
      <TouchableOpacity style={styles.secondary} onPress={() => navigation.goBack()}>
        <Text style={styles.secondaryText}>Not yet — go back</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  scroll: { padding: 20, paddingTop: 56 },
  title: { fontSize: 22, fontWeight: '800', color: BRAND_DARK_GREEN, marginBottom: 16 },
  card: { backgroundColor: BRAND_WHITE, borderRadius: 12, padding: 20, marginBottom: 20 },
  jobTitle: { fontSize: 16, fontWeight: '700', color: BRAND_DARK_GREEN },
  amount: { fontSize: 28, fontWeight: '800', color: BRAND_BROWN, marginVertical: 12 },
  hint: { color: '#666', lineHeight: 22 },
  btn: { backgroundColor: BRAND_YELLOW, padding: 16, borderRadius: 10, alignItems: 'center' },
  btnText: { fontWeight: '800', color: BRAND_DARK_GREEN },
  secondary: { alignItems: 'center', marginTop: 16, padding: 12 },
  secondaryText: { color: BRAND_BROWN, fontWeight: '600' },
});
