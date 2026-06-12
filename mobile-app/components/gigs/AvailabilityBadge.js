import React from 'react';
import { View, Text, StyleSheet } from 'react-native';

const COLORS = {
  available: { bg: '#d4edda', text: '#155724' },
  busy: { bg: '#fff3cd', text: '#856404' },
  unavailable: { bg: '#f8d7da', text: '#721c24' },
};

export default function AvailabilityBadge({ status = 'available' }) {
  const palette = COLORS[status] || COLORS.available;
  const label = status.charAt(0).toUpperCase() + status.slice(1);
  return (
    <View style={[styles.badge, { backgroundColor: palette.bg }]}>
      <Text style={[styles.text, { color: palette.text }]}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 12 },
  text: { fontSize: 10, fontWeight: '700' },
});
