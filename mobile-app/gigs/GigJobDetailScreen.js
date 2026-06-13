import React, { useCallback, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from '../services/api/gigsApi';
import BookingStatusTimeline from '../components/gigs/BookingStatusTimeline';
import ChatPanel from '../components/gigs/ChatPanel';
import { HIRE_STATUS_LABELS } from '../constants/hireConstants';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

export default function GigJobDetailScreen({ navigation, route }) {
  const gigId = route.params?.gigId;
  const { token, user } = useAuth();
  const api = createGigsApi(token);
  const [gig, setGig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [acting, setActing] = useState(false);

  const load = async () => {
    try {
      const res = await api.getGig(gigId);
      setGig(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useFocusEffect(useCallback(() => { load(); }, [gigId, token]));

  const hireStatus = gig?.hire_status || 'requested';
  const isClient = gig?.client?.id === user?.id;
  const isExpert = gig?.selected_freelancer?.id === user?.id;
  const freelancerId = gig?.selected_freelancer?.id;

  const respond = (action) => {
    Alert.alert(
      action === 'accept' ? 'Accept booking?' : 'Decline booking?',
      action === 'accept' ? 'You will be committed to this job.' : 'The client will be notified.',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Confirm',
          onPress: async () => {
            setActing(true);
            try {
              await api.respondToGig(gigId, action);
              await load();
            } catch (e) {
              Alert.alert('Error', e.response?.data?.error || 'Failed');
            } finally {
              setActing(false);
            }
          },
        },
      ]
    );
  };

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={BRAND_BROWN} /></View>;
  }
  if (!gig) {
    return <View style={styles.center}><Text>Job not found</Text></View>;
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()}>
          <Ionicons name="arrow-back" size={22} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Job Details</Text>
        <View style={{ width: 22 }} />
      </View>
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.card}>
          <Text style={styles.title}>{gig.title}</Text>
          <Text style={styles.status}>{HIRE_STATUS_LABELS[hireStatus] || gig.status_display}</Text>
          <BookingStatusTimeline status={hireStatus} />
        </View>

        <View style={styles.card}>
          <Text style={styles.section}>Description</Text>
          <Text style={styles.body}>{gig.description}</Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.section}>Budget</Text>
          <Text style={styles.budget}>
            {gig.currency?.currencyName === 'NGN' ? '₦' : ''}{Number(gig.budget).toLocaleString()}
          </Text>
          {gig.scheduled_date && (
            <Text style={styles.meta}>Scheduled: {gig.scheduled_date} {gig.scheduled_time || ''}</Text>
          )}
          {(gig.location_state || gig.location_area) && (
            <Text style={styles.meta}>
              Location: {[gig.location_area, gig.location_city, gig.location_state].filter(Boolean).join(', ')}
            </Text>
          )}
          {gig.location_address ? <Text style={styles.meta}>{gig.location_address}</Text> : null}
        </View>

        {isExpert && hireStatus === 'requested' && (
          <View style={styles.actionRow}>
            <TouchableOpacity style={styles.declineBtn} onPress={() => respond('decline')} disabled={acting}>
              <Text style={styles.declineText}>Decline</Text>
            </TouchableOpacity>
            <TouchableOpacity style={styles.acceptBtn} onPress={() => respond('accept')} disabled={acting}>
              <Text style={styles.acceptText}>Accept</Text>
            </TouchableOpacity>
          </View>
        )}

        {isClient && ['confirmed', 'in_progress'].includes(hireStatus) && !gig.is_funded && (
          <TouchableOpacity
            style={styles.primaryBtn}
            onPress={() => navigation.navigate('EscrowPayment', { gigId })}
          >
            <Text style={styles.primaryText}>Fund escrow payment</Text>
          </TouchableOpacity>
        )}

        {isClient && gig.is_funded && hireStatus === 'in_progress' && (
          <TouchableOpacity
            style={styles.primaryBtn}
            onPress={async () => {
              try {
                await api.completeGig(gigId);
                navigation.navigate('ReleasePayment', { gigId });
              } catch (e) {
                Alert.alert('Error', e.response?.data?.error || 'Failed');
              }
            }}
          >
            <Text style={styles.primaryText}>Mark complete & release payment</Text>
          </TouchableOpacity>
        )}

        {hireStatus === 'completed' && isClient && (
          <TouchableOpacity
            style={styles.primaryBtn}
            onPress={() => navigation.navigate('ReviewForm', { gigId, reviewedUserId: freelancerId })}
          >
            <Text style={styles.primaryText}>Leave a review</Text>
          </TouchableOpacity>
        )}

        {freelancerId && user?.id && (
          <View style={styles.card}>
            <ChatPanel
              gigsApi={api}
              gigId={gigId}
              freelancerId={freelancerId}
              currentUserId={user.id}
            />
          </View>
        )}

        <TouchableOpacity
          style={styles.linkBtn}
          onPress={() => navigation.navigate('FraudReport', { gigId })}
        >
          <Text style={styles.linkText}>Report an issue</Text>
        </TouchableOpacity>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: BRAND_DARK_GREEN,
    paddingTop: 52,
    paddingBottom: 14,
    paddingHorizontal: 16,
  },
  headerTitle: { fontSize: 18, fontWeight: '800', color: BRAND_YELLOW },
  scroll: { padding: 16, paddingBottom: 40 },
  card: { backgroundColor: BRAND_WHITE, borderRadius: 12, padding: 16, marginBottom: 12 },
  title: { fontSize: 20, fontWeight: '800', color: BRAND_DARK_GREEN },
  status: { color: BRAND_BROWN, fontWeight: '700', marginTop: 4, marginBottom: 8 },
  section: { fontSize: 14, fontWeight: '800', color: BRAND_DARK_GREEN, marginBottom: 6 },
  body: { color: '#444', lineHeight: 22 },
  budget: { fontSize: 22, fontWeight: '800', color: BRAND_BROWN },
  meta: { color: '#666', marginTop: 6, fontSize: 13 },
  actionRow: { flexDirection: 'row', gap: 12, marginBottom: 12 },
  declineBtn: { flex: 1, padding: 14, borderRadius: 8, borderWidth: 1, borderColor: '#ccc', alignItems: 'center', backgroundColor: BRAND_WHITE },
  declineText: { color: '#c0392b', fontWeight: '700' },
  acceptBtn: { flex: 1, padding: 14, borderRadius: 8, backgroundColor: BRAND_YELLOW, alignItems: 'center' },
  acceptText: { color: BRAND_DARK_GREEN, fontWeight: '800' },
  primaryBtn: { backgroundColor: BRAND_YELLOW, padding: 16, borderRadius: 10, alignItems: 'center', marginBottom: 12 },
  primaryText: { fontWeight: '800', color: BRAND_DARK_GREEN },
  linkBtn: { alignItems: 'center', padding: 12 },
  linkText: { color: '#c0392b', fontWeight: '600' },
});
