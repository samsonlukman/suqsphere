import React from 'react';
import { View, TouchableOpacity, Text, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { BRAND_DARK_GREEN, BRAND_YELLOW, gigsTabBarInactiveTint } from '../../theme/brand';

const TABS = [
  { key: 'GigsHome', label: 'Home', icon: 'home' },
  { key: 'ExpertsDirectory', label: 'Search', icon: 'search' },
  { key: 'Categories', label: 'Categories', icon: 'grid' },
  { key: 'GigsDashboard', label: 'Bookings', icon: 'briefcase' },
];

export default function GigsBottomNav({ navigation, activeRoute }) {
  return (
    <View style={styles.bar}>
      {TABS.map((tab) => {
        const active = activeRoute === tab.key;
        return (
          <TouchableOpacity
            key={tab.key}
            style={styles.tab}
            onPress={() => navigation.navigate(tab.key)}
          >
            <Ionicons name={active ? tab.icon : `${tab.icon}-outline`} size={22} color={active ? BRAND_YELLOW : gigsTabBarInactiveTint} />
            <Text style={[styles.label, active && styles.labelActive]}>{tab.label}</Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: 'row',
    backgroundColor: BRAND_DARK_GREEN,
    paddingBottom: 8,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: '#2a3b28',
  },
  tab: { flex: 1, alignItems: 'center' },
  label: { fontSize: 10, color: gigsTabBarInactiveTint, marginTop: 2 },
  labelActive: { color: BRAND_YELLOW, fontWeight: '700' },
});
