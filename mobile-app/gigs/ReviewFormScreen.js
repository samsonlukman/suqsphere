import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from '../services/api/gigsApi';
import RatingStars from '../components/gigs/RatingStars';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_YELLOW } from '../theme/brand';

export default function ReviewFormScreen({ navigation, route }) {
  const { gigId, reviewedUserId } = route.params;
  const { token } = useAuth();
  const api = createGigsApi(token);
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    if (!comment.trim()) {
      Alert.alert('Required', 'Please write a short review comment.');
      return;
    }
    setLoading(true);
    try {
      await api.createReview({
        reviewed_user: reviewedUserId,
        related_gig: gigId,
        rating,
        comment: comment.trim(),
      });
      Alert.alert('Thank you!', 'Your review has been submitted.', [
        { text: 'OK', onPress: () => navigation.navigate('GigsDashboard') },
      ]);
    } catch (e) {
      Alert.alert('Error', e.response?.data?.error || 'Could not submit review');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Leave a review</Text>
      <Text style={styles.sub}>How was your experience with this expert?</Text>

      <View style={styles.starsRow}>
        {[1, 2, 3, 4, 5].map((n) => (
          <TouchableOpacity key={n} onPress={() => setRating(n)} style={styles.starBtn}>
            <RatingStars rating={n <= rating ? 5 : 0} size={28} />
          </TouchableOpacity>
        ))}
      </View>
      <Text style={styles.ratingLabel}>{rating} / 5</Text>

      <Text style={styles.label}>Comment</Text>
      <TextInput
        style={styles.input}
        value={comment}
        onChangeText={setComment}
        multiline
        numberOfLines={5}
        placeholder="Share details about quality, punctuality, and communication..."
      />

      <TouchableOpacity style={styles.btn} onPress={submit} disabled={loading}>
        {loading ? <ActivityIndicator color={BRAND_DARK_GREEN} /> : <Text style={styles.btnText}>Submit review</Text>}
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG, padding: 20, paddingTop: 56 },
  title: { fontSize: 22, fontWeight: '800', color: BRAND_DARK_GREEN },
  sub: { color: '#666', marginTop: 4, marginBottom: 20 },
  starsRow: { flexDirection: 'row', justifyContent: 'center', gap: 8, marginBottom: 8 },
  starBtn: { padding: 4 },
  ratingLabel: { textAlign: 'center', fontWeight: '700', color: BRAND_BROWN, marginBottom: 20 },
  label: { fontWeight: '700', color: BRAND_DARK_GREEN, marginBottom: 6 },
  input: {
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    padding: 12,
    minHeight: 120,
    textAlignVertical: 'top',
  },
  btn: { backgroundColor: BRAND_YELLOW, padding: 16, borderRadius: 10, alignItems: 'center', marginTop: 24 },
  btnText: { fontWeight: '800', color: BRAND_DARK_GREEN },
});
