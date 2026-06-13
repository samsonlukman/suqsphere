import React from 'react';
import { TouchableOpacity, Text, StyleSheet, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_WHITE, BRAND_YELLOW } from '../../theme/brand';

export default function CategoryCard({ category, onPress, iconName = 'construct' }) {
  return (
    <TouchableOpacity style={styles.card} onPress={onPress} activeOpacity={0.85}>
      <View style={styles.iconWrap}>
        <Ionicons name={iconName} size={22} color={BRAND_BROWN} />
      </View>
      <Text style={styles.name} numberOfLines={2}>{category.name}</Text>
      {category.description ? (
        <Text style={styles.desc} numberOfLines={2}>{category.description}</Text>
      ) : null}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  card: {
    width: '47%',
    backgroundColor: BRAND_WHITE,
    borderRadius: 12,
    padding: 14,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#e8e4de',
  },
  iconWrap: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: BRAND_YELLOW,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 8,
  },
  name: { fontSize: 14, fontWeight: '700', color: BRAND_DARK_GREEN },
  desc: { fontSize: 11, color: '#777', marginTop: 4 },
});
