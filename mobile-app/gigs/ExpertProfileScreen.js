import React, { useCallback, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  Image,
  TouchableOpacity,
  ActivityIndicator,
  FlatList,
} from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi, mediaUrl } from '../services/api/gigsApi';
import RatingStars from '../components/gigs/RatingStars';
import AvailabilityBadge from '../components/gigs/AvailabilityBadge';
import BookingModal from '../components/gigs/BookingModal';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

export default function ExpertProfileScreen({ navigation, route }) {
  const { userId } = route.params;
  const { token, user } = useAuth();
  const api = createGigsApi(token);
  const [expert, setExpert] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [bookingOpen, setBookingOpen] = useState(false);
  const [bookingLoading, setBookingLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [expertRes, reviewsRes] = await Promise.all([
        api.getExpert(userId),
        api.getReviews(userId),
      ]);
      setExpert(expertRes.data);
      setReviews(reviewsRes.data || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useFocusEffect(useCallback(() => { load(); }, [userId, token]));

  const handleBook = async (payload) => {
    setBookingLoading(true);
    try {
      const res = await api.bookExpert(payload);
      setBookingOpen(false);
      navigation.navigate('GigJobDetail', { gigId: res.data.id });
    } catch (e) {
      console.error(e);
      alert(e.response?.data?.error || 'Booking failed');
    } finally {
      setBookingLoading(false);
    }
  };

  if (loading) {
    return <View style={styles.center}><ActivityIndicator size="large" color={BRAND_BROWN} /></View>;
  }
  if (!expert) {
    return <View style={styles.center}><Text>Expert not found</Text></View>;
  }

  const avatar = mediaUrl(expert.avatar);
  const photos = expert.profile?.work_photos || [];

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()}>
          <Ionicons name="arrow-back" size={22} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Expert Profile</Text>
        <View style={{ width: 22 }} />
      </View>
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.hero}>
          {avatar ? (
            <Image source={{ uri: avatar }} style={styles.avatar} />
          ) : (
            <View style={[styles.avatar, styles.avatarFallback]}>
              <Text style={styles.initials}>{(expert.name || '?').charAt(0)}</Text>
            </View>
          )}
          <Text style={styles.name}>{expert.name}</Text>
          <Text style={styles.skill}>{expert.primary_skill?.name}</Text>
          <RatingStars rating={expert.rating} showValue />
          <View style={styles.badges}>
            <AvailabilityBadge status={expert.availability} />
            {expert.is_verified && (
              <View style={styles.verified}><Ionicons name="shield-checkmark" size={14} color={BRAND_BROWN} /><Text style={styles.verifiedText}>Verified</Text></View>
            )}
          </View>
          {expert.hourly_rate != null && (
            <Text style={styles.rate}>₦{Number(expert.hourly_rate).toLocaleString()}/hr</Text>
          )}
        </View>

        <Text style={styles.section}>About</Text>
        <Text style={styles.bio}>{expert.bio || 'No bio provided.'}</Text>

        <Text style={styles.section}>Location</Text>
        <Text style={styles.meta}>{[expert.city, expert.state, expert.country].filter(Boolean).join(', ')}</Text>

        {photos.length > 0 && (
          <>
            <Text style={styles.section}>Portfolio</Text>
            <FlatList
              horizontal
              data={photos}
              keyExtractor={(item) => String(item.id)}
              showsHorizontalScrollIndicator={false}
              renderItem={({ item }) => (
                <Image source={{ uri: mediaUrl(item.image) }} style={styles.portfolioImg} />
              )}
            />
          </>
        )}

        <Text style={styles.section}>Reviews ({reviews.length})</Text>
        {reviews.length === 0 ? (
          <Text style={styles.meta}>No reviews yet.</Text>
        ) : (
          reviews.slice(0, 5).map((r) => (
            <View key={r.id} style={styles.review}>
              <RatingStars rating={r.rating} size={12} />
              <Text style={styles.reviewComment}>{r.comment}</Text>
            </View>
          ))
        )}
      </ScrollView>

      {user?.id !== userId && (
        <TouchableOpacity style={styles.bookBtn} onPress={() => setBookingOpen(true)}>
          <Text style={styles.bookText}>Book this expert</Text>
        </TouchableOpacity>
      )}

      <BookingModal
        visible={bookingOpen}
        onClose={() => setBookingOpen(false)}
        expert={expert}
        onSubmit={handleBook}
        loading={bookingLoading}
      />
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
  scroll: { padding: 16, paddingBottom: 100 },
  hero: { alignItems: 'center', backgroundColor: BRAND_WHITE, borderRadius: 12, padding: 20, marginBottom: 16 },
  avatar: { width: 96, height: 96, borderRadius: 48 },
  avatarFallback: { backgroundColor: '#eee', alignItems: 'center', justifyContent: 'center' },
  initials: { fontSize: 36, fontWeight: '800', color: BRAND_BROWN },
  name: { fontSize: 22, fontWeight: '800', color: BRAND_DARK_GREEN, marginTop: 12 },
  skill: { color: BRAND_BROWN, fontWeight: '600', marginTop: 4 },
  badges: { flexDirection: 'row', gap: 8, marginTop: 8 },
  verified: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  verifiedText: { fontSize: 12, color: BRAND_BROWN, fontWeight: '600' },
  rate: { fontSize: 18, fontWeight: '800', color: BRAND_BROWN, marginTop: 8 },
  section: { fontSize: 16, fontWeight: '800', color: BRAND_DARK_GREEN, marginTop: 12, marginBottom: 6 },
  bio: { color: '#444', lineHeight: 22 },
  meta: { color: '#666' },
  portfolioImg: { width: 120, height: 90, borderRadius: 8, marginRight: 8 },
  review: { backgroundColor: BRAND_WHITE, padding: 12, borderRadius: 8, marginBottom: 8 },
  reviewComment: { marginTop: 4, color: '#444' },
  bookBtn: {
    position: 'absolute',
    bottom: 24,
    left: 16,
    right: 16,
    backgroundColor: BRAND_YELLOW,
    padding: 16,
    borderRadius: 10,
    alignItems: 'center',
  },
  bookText: { fontWeight: '800', color: BRAND_DARK_GREEN, fontSize: 16 },
});
