import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { BRAND_BROWN, BRAND_MUTED } from '../../theme/brand';

export default function RatingStars({ rating = 0, size = 14, showValue = false, style }) {
  const stars = [];
  const rounded = Math.round(rating * 2) / 2;
  for (let i = 1; i <= 5; i += 1) {
    let icon = 'star-outline';
    if (i <= rounded) icon = 'star';
    else if (i - 0.5 === rounded) icon = 'star-half';
    stars.push(
      <Ionicons key={i} name={icon} size={size} color={BRAND_BROWN} style={styles.star} />
    );
  }
  return (
    <View style={[styles.row, style]}>
      {stars}
      {showValue && <Text style={styles.value}>{Number(rating || 0).toFixed(1)}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center' },
  star: { marginRight: 1 },
  value: { marginLeft: 4, fontSize: 12, color: BRAND_MUTED, fontWeight: '600' },
});
