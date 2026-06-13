import React from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_LIGHT_BG, BRAND_WHITE, BRAND_YELLOW } from '../theme/brand';

const CLIENT_STEPS = [
  { icon: 'search', title: 'Find an expert', desc: 'Browse by category, location, and ratings.' },
  { icon: 'calendar', title: 'Book directly', desc: 'Send job details, schedule, and budget.' },
  { icon: 'card', title: 'Pay via escrow', desc: 'Funds are held safely until work is done.' },
  { icon: 'star', title: 'Review', desc: 'Rate your expert and help others choose.' },
];

const EXPERT_STEPS = [
  { icon: 'person-add', title: 'Create profile', desc: 'List your skills, portfolio, and rates.' },
  { icon: 'notifications', title: 'Receive bookings', desc: 'Accept or decline client requests.' },
  { icon: 'construct', title: 'Complete the job', desc: 'Communicate in-app and deliver quality work.' },
  { icon: 'cash', title: 'Get paid', desc: 'Payment released after client confirmation.' },
];

export default function HowItWorksScreen({ navigation }) {
  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.scroll}>
      <TouchableOpacity onPress={() => navigation.goBack()}>
        <Text style={styles.back}>← Back</Text>
      </TouchableOpacity>
      <Text style={styles.title}>How SuqSphere Hire works</Text>

      <Text style={styles.section}>For clients</Text>
      {CLIENT_STEPS.map((step, i) => (
        <View key={step.title} style={styles.step}>
          <View style={styles.iconWrap}>
            <Ionicons name={step.icon} size={22} color={BRAND_BROWN} />
          </View>
          <View style={styles.stepBody}>
            <Text style={styles.stepTitle}>{i + 1}. {step.title}</Text>
            <Text style={styles.stepDesc}>{step.desc}</Text>
          </View>
        </View>
      ))}

      <Text style={styles.section}>For experts</Text>
      {EXPERT_STEPS.map((step, i) => (
        <View key={step.title} style={styles.step}>
          <View style={styles.iconWrap}>
            <Ionicons name={step.icon} size={22} color={BRAND_BROWN} />
          </View>
          <View style={styles.stepBody}>
            <Text style={styles.stepTitle}>{i + 1}. {step.title}</Text>
            <Text style={styles.stepDesc}>{step.desc}</Text>
          </View>
        </View>
      ))}

      <TouchableOpacity style={styles.cta} onPress={() => navigation.navigate('ExpertsDirectory')}>
        <Text style={styles.ctaText}>Start browsing experts</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: BRAND_LIGHT_BG },
  scroll: { padding: 20, paddingTop: 56, paddingBottom: 40 },
  back: { color: BRAND_BROWN, fontWeight: '600', marginBottom: 8 },
  title: { fontSize: 24, fontWeight: '800', color: BRAND_DARK_GREEN, marginBottom: 20 },
  section: { fontSize: 18, fontWeight: '800', color: BRAND_BROWN, marginTop: 16, marginBottom: 12 },
  step: { flexDirection: 'row', backgroundColor: BRAND_WHITE, borderRadius: 10, padding: 14, marginBottom: 10 },
  iconWrap: { width: 44, height: 44, borderRadius: 22, backgroundColor: BRAND_YELLOW, alignItems: 'center', justifyContent: 'center', marginRight: 12 },
  stepBody: { flex: 1 },
  stepTitle: { fontWeight: '700', color: BRAND_DARK_GREEN },
  stepDesc: { color: '#666', marginTop: 4, fontSize: 13, lineHeight: 20 },
  cta: { backgroundColor: BRAND_DARK_GREEN, padding: 16, borderRadius: 10, alignItems: 'center', marginTop: 24 },
  ctaText: { color: BRAND_YELLOW, fontWeight: '800' },
});
