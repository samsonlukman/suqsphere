import React, { useCallback, useState } from 'react';
import { View, Text, StyleSheet, FlatList, ActivityIndicator, TouchableOpacity } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../contexts/AuthContext';
import { createGigsApi } from '../services/api/gigsApi';
import CategoryCard from '../components/gigs/CategoryCard';
import GigsBottomNav from '../components/gigs/GigsBottomNav';
import { HIRE_CATEGORIES } from '../constants/hireConstants';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_YELLOW } from '../theme/brand';

const ICON_MAP = {
  plumber: 'water',
  electrician: 'flash',
  carpenter: 'hammer',
  mechanic: 'car',
  'ac-technician': 'snow',
  'generator-repair': 'battery-charging',
  painter: 'color-palette',
  welder: 'flame',
  tailor: 'cut',
  vulcanizer: 'ellipse',
  'phone-repair': 'phone-portrait',
  'computer-repair': 'laptop',
  mason: 'cube',
  tiler: 'grid',
  'pop-ceiling': 'square',
  'aluminium-fitter': 'albums',
};

export default function CategoriesScreen({ navigation }) {
  const { token } = useAuth();
  const api = createGigsApi(token);
  const [skills, setSkills] = useState([]);
  const [loading, setLoading] = useState(true);

  useFocusEffect(useCallback(() => {
    (async () => {
      try {
        const res = await api.listSkills();
        setSkills(res.data?.length ? res.data : HIRE_CATEGORIES.map((c, i) => ({
          id: i + 1,
          slug: c.id,
          name: c.name,
          description: c.description,
          icon: c.icon,
        })));
      } catch (e) {
        setSkills(HIRE_CATEGORIES.map((c, i) => ({
          id: i + 1,
          slug: c.id,
          name: c.name,
          description: c.description,
        })));
      } finally {
        setLoading(false);
      }
    })();
  }, [token]));

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.navigate('GigsHome')}>
          <Ionicons name="arrow-back" size={22} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Categories</Text>
        <View style={{ width: 22 }} />
      </View>
      {loading ? (
        <ActivityIndicator style={{ marginTop: 40 }} color={BRAND_BROWN} />
      ) : (
        <FlatList
          data={skills}
          numColumns={2}
          columnWrapperStyle={styles.row}
          contentContainerStyle={styles.list}
          keyExtractor={(item) => String(item.id || item.slug)}
          renderItem={({ item }) => (
            <CategoryCard
              category={item}
              iconName={ICON_MAP[item.slug] || 'construct'}
              onPress={() => navigation.navigate('ExpertsDirectory', { categorySlug: item.slug })}
            />
          )}
        />
      )}
      <GigsBottomNav navigation={navigation} activeRoute="Categories" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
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
  list: { padding: 12, paddingBottom: 80 },
  row: { justifyContent: 'space-between' },
});
