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
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const EscrowPaymentScreen = ({ route, navigation }) => {
  const { gigId } = route.params;
  const { token, user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [gig, setGig] = useState(null);
  const [escrow, setEscrow] = useState(null);
  const [amount, setAmount] = useState('');

  useEffect(() => {
    fetchGig();
    fetchEscrow();
  }, [gigId]);

  const fetchGig = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/gigs/${gigId}/`);
      setGig(response.data);
      if (response.data.selected_application) {
        setAmount(response.data.selected_application.proposed_price?.toString() || '');
      }
    } catch (error) {
      console.error('Error fetching gig:', error);
    }
  };

  const fetchEscrow = async () => {
    try {
      // Check if escrow exists for this gig
      const response = await axios.get(
        `${API_BASE_URL}/api/gigs/${gigId}/`,
        { headers: { Authorization: `Token ${token}` } }
      );
      if (response.data.escrow_transaction_ref) {
        // Fetch escrow details
        // Note: You may need to add an endpoint to get escrow by gig_id
      }
    } catch (error) {
      console.error('Error fetching escrow:', error);
    }
  };

  const handleInitializeEscrow = async () => {
    if (!amount || parseFloat(amount) <= 0) {
      Alert.alert('Error', 'Please enter a valid amount');
      return;
    }

    Alert.alert(
      'Initialize Escrow',
      `You are about to make an escrow payment of ${gig?.currency?.currencyName || 'NGN'} ${parseFloat(amount).toLocaleString()}. This amount will be held until the gig is completed.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Continue',
          onPress: async () => {
            try {
              setLoading(true);
              const response = await axios.post(
                `${API_BASE_URL}/api/escrow/initialize/${gigId}/`,
                { amount: parseFloat(amount) },
                {
                  headers: { Authorization: `Token ${token}` },
                }
              );

              if (response.data.payment_link) {
                // Open Flutterwave payment link
                const supported = await Linking.canOpenURL(response.data.payment_link);
                if (supported) {
                  await Linking.openURL(response.data.payment_link);
                  Alert.alert(
                    'Payment Initialized',
                    'Complete your payment on the next screen. We will verify payment automatically.',
                    [{ text: 'OK', onPress: () => navigation.goBack() }]
                  );
                } else {
                  Alert.alert('Error', 'Cannot open payment link');
                }
              }
            } catch (error) {
              console.error('Error initializing escrow:', error);
              Alert.alert('Error', error.response?.data?.error || 'Failed to initialize payment');
            } finally {
              setLoading(false);
            }
          },
        },
      ]
    );
  };

  const handleReleaseEscrow = async () => {
    if (!escrow) return;

    Alert.alert(
      'Release Escrow',
      'Are you sure you want to release the escrow payment to the freelancer?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Release',
          onPress: async () => {
            try {
              setLoading(true);
              await axios.post(
                `${API_BASE_URL}/api/escrow/${escrow.id}/release/`,
                {},
                { headers: { Authorization: `Token ${token}` } }
              );
              Alert.alert('Success', 'Escrow released to freelancer');
              fetchEscrow();
            } catch (error) {
              Alert.alert('Error', 'Failed to release escrow');
            } finally {
              setLoading(false);
            }
          },
        },
      ]
    );
  };

  if (!gig) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={BRAND_DARK_GREEN} />
      </View>
    );
  }

  const currencySymbol = gig.currency?.currencyName === 'NGN' ? '₦' : gig.currency?.currencyName || '';
  const isClient = user && gig.client?.id === user.id;
  const hasEscrow = gig.escrow_status && gig.escrow_status !== 'pending';

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()}>
          <Ionicons name="arrow-back" size={24} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Escrow Payment</Text>
        <View style={{ width: 24 }} />
      </View>

      <View style={styles.card}>
        <View style={styles.gigInfo}>
          <Text style={styles.gigTitle}>{gig.title}</Text>
          <Text style={styles.freelancerInfo}>
            Freelancer: {gig.selected_freelancer?.first_name} {gig.selected_freelancer?.last_name}
          </Text>
        </View>

        {hasEscrow ? (
          <View style={styles.escrowStatusContainer}>
            <Ionicons
              name={getEscrowIcon(gig.escrow_status)}
              size={48}
              color={getEscrowColor(gig.escrow_status)}
            />
            <Text style={styles.escrowStatusTitle}>
              Escrow Status: {gig.escrow_status.charAt(0).toUpperCase() + gig.escrow_status.slice(1)}
            </Text>
            {gig.escrow_amount && (
              <Text style={styles.escrowAmount}>
                Amount: {currencySymbol}{parseFloat(gig.escrow_amount).toLocaleString()}
              </Text>
            )}
            {gig.escrow_status === 'held' && isClient && gig.status === 'completed' && (
              <TouchableOpacity
                style={styles.releaseButton}
                onPress={handleReleaseEscrow}
                disabled={loading}
              >
                {loading ? (
                  <ActivityIndicator color={BRAND_YELLOW} />
                ) : (
                  <>
                    <Ionicons name="unlock" size={20} color={BRAND_YELLOW} />
                    <Text style={styles.releaseButtonText}>Release Escrow</Text>
                  </>
                )}
              </TouchableOpacity>
            )}
          </View>
        ) : (
          <View>
            <Text style={styles.label}>Escrow Amount *</Text>
            <View style={styles.amountContainer}>
              <Text style={styles.currencySymbol}>{currencySymbol}</Text>
              <TextInput
                style={styles.amountInput}
                placeholder="0.00"
                value={amount}
                onChangeText={setAmount}
                keyboardType="decimal-pad"
                placeholderTextColor="#999"
              />
            </View>
            <Text style={styles.hint}>
              Suggested: {currencySymbol}{parseFloat(gig.selected_application?.proposed_price || gig.budget).toLocaleString()}
            </Text>

            <View style={styles.infoBox}>
              <Ionicons name="information-circle" size={20} color={BRAND_DARK_GREEN} />
              <Text style={styles.infoText}>
                Escrow payments are held securely until the gig is completed. Once you mark the gig as completed, you can release the payment to the freelancer.
              </Text>
            </View>

            {isClient && (
              <TouchableOpacity
                style={[styles.initiateButton, loading && styles.initiateButtonDisabled]}
                onPress={handleInitializeEscrow}
                disabled={loading}
              >
                {loading ? (
                  <ActivityIndicator color={BRAND_YELLOW} />
                ) : (
                  <>
                    <Ionicons name="lock-closed" size={20} color={BRAND_YELLOW} />
                    <Text style={styles.initiateButtonText}>Initialize Escrow Payment</Text>
                  </>
                )}
              </TouchableOpacity>
            )}
          </View>
        )}
      </View>
    </ScrollView>
  );
};

const getEscrowIcon = (status) => {
  switch (status) {
    case 'held': return 'lock-closed';
    case 'released': return 'checkmark-circle';
    case 'refunded': return 'arrow-undo';
    default: return 'time';
  }
};

const getEscrowColor = (status) => {
  switch (status) {
    case 'held': return '#2196F3';
    case 'released': return '#4CAF50';
    case 'refunded': return '#FF9800';
    default: return '#9E9E9E';
  }
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  contentContainer: {
    paddingBottom: 40,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    backgroundColor: BRAND_DARK_GREEN,
    paddingTop: 50,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: BRAND_YELLOW,
  },
  card: {
    backgroundColor: '#fff',
    margin: 16,
    borderRadius: 12,
    padding: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  gigInfo: {
    marginBottom: 24,
    paddingBottom: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#f0f0f0',
  },
  gigTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginBottom: 8,
  },
  freelancerInfo: {
    fontSize: 14,
    color: '#666',
  },
  label: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
    marginBottom: 8,
  },
  amountContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ddd',
    paddingLeft: 12,
    marginBottom: 8,
  },
  currencySymbol: {
    fontSize: 18,
    fontWeight: '600',
    color: BRAND_BROWN,
    marginRight: 8,
  },
  amountInput: {
    flex: 1,
    padding: 12,
    fontSize: 18,
    color: '#333',
  },
  hint: {
    fontSize: 12,
    color: '#666',
    marginBottom: 16,
    fontStyle: 'italic',
  },
  infoBox: {
    flexDirection: 'row',
    backgroundColor: '#E8F5E9',
    padding: 12,
    borderRadius: 8,
    marginBottom: 20,
  },
  infoText: {
    flex: 1,
    marginLeft: 8,
    fontSize: 13,
    color: BRAND_DARK_GREEN,
    lineHeight: 18,
  },
  initiateButton: {
    backgroundColor: BRAND_DARK_GREEN,
    borderRadius: 8,
    padding: 16,
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    gap: 8,
  },
  initiateButtonDisabled: {
    opacity: 0.6,
  },
  initiateButtonText: {
    color: BRAND_YELLOW,
    fontSize: 16,
    fontWeight: 'bold',
  },
  escrowStatusContainer: {
    alignItems: 'center',
    padding: 20,
  },
  escrowStatusTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginTop: 16,
    marginBottom: 8,
  },
  escrowAmount: {
    fontSize: 16,
    color: BRAND_BROWN,
    fontWeight: '600',
    marginBottom: 24,
  },
  releaseButton: {
    backgroundColor: BRAND_DARK_GREEN,
    borderRadius: 8,
    padding: 16,
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    gap: 8,
    marginTop: 8,
  },
  releaseButtonText: {
    color: BRAND_YELLOW,
    fontSize: 16,
    fontWeight: 'bold',
  },
});

export default EscrowPaymentScreen;

