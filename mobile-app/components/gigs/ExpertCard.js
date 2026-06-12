import React from 'react';
import { View, Text, Image, TouchableOpacity, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import RatingStars from './RatingStars';
import AvailabilityBadge from './AvailabilityBadge';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_MUTED, BRAND_WHITE, BRAND_YELLOW } from '../../theme/brand';
import { mediaUrl } from '../../services/api/gigsApi';

export default function ExpertCard({ expert, onPress, compact = false }) {
  const skillName = expert.primary_skill?.name || expert.skills?.[0]?.name || 'Expert';
  const location = [expert.city, expert.state].filter(Boolean).join(', ');
  const avatar = mediaUrl(expert.avatar);

  return (
    <TouchableOpacity style={[styles.card, compact && styles.cardCompact]} onPress={onPress} activeOpacity={0.85}>
      <View style={styles.row}>
        {avatar ? (
          <Image source={{ uri: avatar }} style={styles.avatar} />
        ) : (
          <View style={[styles.avatar, styles.avatarFallback]}>
            <Text style={styles.initials}>{(expert.name || '?').charAt(0)}</Text>
          </View>
        )}
        <View style={styles.body}>
          <View style={styles.titleRow}>
            <Text style={styles.name} numberOfLines={1}>{expert.name}</Text>
            {expert.is_verified && <Ionicons name="checkmark-circle" size={16} color={BRAND_BROWN} />}
          </View>
          <Text style={styles.skill}>{skillName}</Text>
          <RatingStars rating={expert.rating} size={12} showValue />
          <View style={styles.metaRow}>
            <AvailabilityBadge status={expert.availability} />
            {location ? <Text style={styles.location}>{location}</Text> : null}
          </View>
        </View>
        <View style={styles.side}>
          {expert.hourly_rate != null && (
            <Text style={styles.rate}>₦{Number(expert.hourly_rate).toLocaleString()}<Text style={styles.perHr}>/hr</Text></Text>
          )}
          <Ionicons name="chevron-forward" size={18} color={BRAND_MUTED} />
        </View>
      </View>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: BRAND_WHITE,
    borderRadius: 12,
    padding: 14,
    marginBottom: 10,
    borderWidth: 1,
    borderColor: '#e8e4de',
  },
  cardCompact: { padding: 10 },
  row: { flexDirection: 'row', alignItems: 'center' },
  avatar: { width: 56, height: 56, borderRadius: 28, marginRight: 12 },
  avatarFallback: { backgroundColor: BRAND_LIGHT_BG, alignItems: 'center', justifyContent: 'center' },
  initials: { fontSize: 20, fontWeight: '700', color: BRAND_BROWN },
  body: { flex: 1 },
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  name: { fontSize: 16, fontWeight: '700', color: BRAND_DARK_GREEN, flexShrink: 1 },
  skill: { fontSize: 13, color: BRAND_BROWN, marginTop: 2, fontWeight: '600' },
  metaRow: { flexDirection: 'row', alignItems: 'center', marginTop: 6, gap: 8, flexWrap: 'wrap' },
  location: { fontSize: 11, color: BRAND_MUTED },
  side: { alignItems: 'flex-end', marginLeft: 8 },
  rate: { fontSize: 14, fontWeight: '800', color: BRAND_BROWN, marginBottom: 4 },
  perHr: { fontSize: 10, fontWeight: '400', color: BRAND_MUTED },
});
