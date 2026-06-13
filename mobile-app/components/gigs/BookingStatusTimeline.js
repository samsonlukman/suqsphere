import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_MUTED, BRAND_YELLOW } from '../../theme/brand';

const STEPS = [
  { key: 'requested', label: 'Requested' },
  { key: 'confirmed', label: 'Confirmed' },
  { key: 'in_progress', label: 'In Progress' },
  { key: 'completed', label: 'Completed' },
];

const ORDER = { requested: 0, confirmed: 1, in_progress: 2, completed: 3, cancelled: -1 };

export default function BookingStatusTimeline({ status = 'requested' }) {
  if (status === 'cancelled') {
    return (
      <View style={styles.cancelled}>
        <Ionicons name="close-circle" size={18} color="#c0392b" />
        <Text style={styles.cancelledText}>Booking cancelled</Text>
      </View>
    );
  }
  const current = ORDER[status] ?? 0;
  return (
    <View style={styles.wrap}>
      {STEPS.map((step, index) => {
        const done = index <= current;
        const active = index === current;
        return (
          <View key={step.key} style={styles.step}>
            <View style={[styles.dot, done && styles.dotDone, active && styles.dotActive]}>
              {done ? <Ionicons name="checkmark" size={12} color={BRAND_DARK_GREEN} /> : null}
            </View>
            <Text style={[styles.label, active && styles.labelActive]}>{step.label}</Text>
            {index < STEPS.length - 1 && <View style={[styles.line, index < current && styles.lineDone]} />}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 8 },
  step: { flex: 1, alignItems: 'center', position: 'relative' },
  dot: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 2,
    borderColor: '#ccc',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#fff',
    zIndex: 1,
  },
  dotDone: { borderColor: BRAND_YELLOW, backgroundColor: BRAND_YELLOW },
  dotActive: { borderColor: BRAND_BROWN },
  label: { fontSize: 9, color: BRAND_MUTED, marginTop: 4, textAlign: 'center' },
  labelActive: { color: BRAND_DARK_GREEN, fontWeight: '700' },
  line: {
    position: 'absolute',
    top: 10,
    left: '55%',
    right: '-45%',
    height: 2,
    backgroundColor: '#ddd',
    zIndex: 0,
  },
  lineDone: { backgroundColor: BRAND_YELLOW },
  cancelled: { flexDirection: 'row', alignItems: 'center', gap: 8, padding: 8 },
  cancelledText: { color: '#c0392b', fontWeight: '600' },
});
