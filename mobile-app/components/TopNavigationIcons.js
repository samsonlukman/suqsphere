/**
 * Top Navigation Icons Component
 * 
 * Add this to your existing top navigation bar where other icons (Market, etc.) are located.
 * 
 * Usage:
 * import TopNavigationIcons from './components/TopNavigationIcons';
 * 
 * <TopNavigationIcons navigation={navigation} />
 */

import React from 'react';
import { View, StyleSheet, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

const BRAND_YELLOW = '#fee367';
const BRAND_DARK_GREEN = '#354b32';

const TopNavigationIcons = ({ navigation }) => {
  return (
    <View style={styles.container}>
      {/* Gigs Icon */}
      <TouchableOpacity
        style={styles.iconButton}
        onPress={() => navigation.navigate('GigsStack', { screen: 'GigsDashboard' })}
        hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
      >
        <Ionicons name="briefcase" size={24} color={BRAND_YELLOW} />
      </TouchableOpacity>

      {/* Jobs Icon */}
      <TouchableOpacity
        style={styles.iconButton}
        onPress={() => navigation.navigate('MyJobsHub')}
        hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
      >
        <Ionicons name="business" size={24} color={BRAND_YELLOW} />
      </TouchableOpacity>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
    marginRight: 8,
  },
  iconButton: {
    padding: 4,
  },
});

export default TopNavigationIcons;

/**
 * ALTERNATIVE: If you prefer inline icons, add these directly where your Market icon is:
 * 
 * <TouchableOpacity
 *   onPress={() => navigation.navigate('GigsStack', { screen: 'GigsDashboard' })}
 *   style={{ marginRight: 16 }}
 * >
 *   <Ionicons name="briefcase" size={24} color="#fee367" />
 * </TouchableOpacity>
 * 
 * <TouchableOpacity
 *   onPress={() => navigation.navigate('MyJobsHub')}
 *   style={{ marginRight: 16 }}
 * >
 *   <Ionicons name="business" size={24} color="#fee367" />
 * </TouchableOpacity>
 */

