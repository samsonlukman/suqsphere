import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  Linking,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from './api/gigsApi';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

const EscrowPaymentScreen = ({ route, navigation }) => {
  const { gigId } = route.params;
  const { token } = useAuth();
  const api = createGigsApi(token);
  const [loading, setLoading] = useState(false);
  const [gig, setGig] = useState(null);
  const [fetching, setFetching] = useState(true);

  useEffect(() => {
    loadGig();
  }, [gigId, token]);

  const loadGig = async () => {
    setFetching(true);
    try {
      const response = await api.getGig(gigId);
      setGig(response.data);
    } catch (error) {
      console.error('Error fetching gig:', error);
    } finally {
      setFetching(false);
    }
  };

  const amount = gig?.budget ? Number(gig.budget) : 0;
  const currencyLabel = gig?.currency?.currencyName === 'NGN' ? '₦' : (gig?.currency?.currencyName || '₦');

  const handleFund = async () => {
    if (!amount || amount <= 0) {
      Alert.alert('Error', 'Invalid gig budget');
      return;
    }

    Alert.alert(
      'Fund escrow',
      `Pay ${currencyLabel}${amount.toLocaleString()} into escrow. Funds are held until the job is completed.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Continue',
          onPress: async () => {
            setLoading(true);
            try {
              const fundRes = await api.fundGig(gigId);
              if (fundRes.data?.payment_link) {
                const supported = await Linking.canOpenURL(fundRes.data.payment_link);
                if (supported) {
                  await Linking.openURL(fundRes.data.payment_link);
                  Alert.alert(
                    'Payment',
                    'Complete payment in your browser. Return here to verify.',
                    [{ text: 'OK', onPress: () => navigation.navigate('GigJobDetail', { gigId }) }]
                  );
                  return;
                }
              }
              Alert.alert(
                'Funding',
                fundRes.data?.message || fundRes.data?.error || 'Use your SuqSphere wallet to fund this booking if card checkout is unavailable.',
                [{ text: 'OK', onPress: () => navigation.goBack() }]
              );
            } catch (error) {
              const code = error.response?.data?.code;
              const msg = error.response?.data?.error || 'Payment could not be started.';
              if (code === 'gig_funding_unavailable' || code === 'escrow_card_unavailable') {
                Alert.alert(
                  'Wallet payment',
                  'Card escrow is not available. Please fund this booking using your SuqSphere wallet in the main app.',
                  [{ text: 'OK' }]
                );
              } else {
                Alert.alert('Error', msg);
              }
            } finally {
              setLoading(false);
            }
          },
        },
      ]
    );
  };

  if (fetching) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color={BRAND_BROWN} />
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.scroll}>
      <TouchableOpacity onPress={() => navigation.goBack()} style={styles.back}>
        <Ionicons name="arrow-back" size={22} color={BRAND_BROWN} />
      </TouchableOpacity>

      <Text style={styles.title}>Escrow payment</Text>
      <Text style={styles.subtitle}>{gig?.title}</Text>

      <View style={styles.card}>
        <View style={styles.row}>
          <Ionicons name="shield-checkmark" size={28} color={BRAND_BROWN} />
          <Text style={styles.shieldText}>Protected by SuqSphere escrow</Text>
        </View>
        <Text style={styles.amount}>{currencyLabel}{amount.toLocaleString()}</Text>
        <Text style={styles.hint}>
          Payment is held securely until you confirm the job is complete. Never pay outside the app.
        </Text>
        {gig?.is_funded && (
          <View style={styles.fundedBadge}>
            <Text style={styles.fundedText}>Already funded</Text>
          </View>
        )}
      </View>

      {!gig?.is_funded && (
        <TouchableOpacity style={styles.payBtn} onPress={handleFund} disabled={loading}>
          {loading ? (
            <ActivityIndicator color={BRAND_DARK_GREEN} />
          ) : (
            <Text style={styles.payText}>Pay into escrow</Text>
          )}
        </TouchableOpacity>
      )}

      <TouchableOpacity
        style={styles.secondaryBtn}
        onPress={() => navigation.navigate('GigJobDetail', { gigId })}
      >
        <Text style={styles.secondaryText}>Back to job details</Text>
      </TouchableOpacity>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  scroll: { padding: 20, paddingTop: 52, paddingBottom: 40 },
  back: { marginBottom: 12 },
  title: { fontSize: 24, fontWeight: '800', color: BRAND_DARK_GREEN },
  subtitle: { color: '#666', marginTop: 4, marginBottom: 20 },
  card: { backgroundColor: BRAND_WHITE, borderRadius: 12, padding: 20, marginBottom: 20 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 12 },
  shieldText: { fontWeight: '700', color: BRAND_DARK_GREEN },
  amount: { fontSize: 32, fontWeight: '800', color: BRAND_BROWN, marginBottom: 12 },
  hint: { color: '#666', lineHeight: 22 },
  fundedBadge: { marginTop: 12, backgroundColor: '#d4edda', padding: 10, borderRadius: 8 },
  fundedText: { color: '#155724', fontWeight: '700', textAlign: 'center' },
  payBtn: { backgroundColor: BRAND_YELLOW, padding: 16, borderRadius: 10, alignItems: 'center' },
  payText: { fontWeight: '800', color: BRAND_DARK_GREEN, fontSize: 16 },
  secondaryBtn: { alignItems: 'center', marginTop: 16, padding: 12 },
  secondaryText: { color: BRAND_BROWN, fontWeight: '600' },
});

export default EscrowPaymentScreen;
