/**
 * SuqSphere Hire (Gigs) feature navigator.
 * Mount as the Services tab stack or a root stack screen in the main app.
 */
import React from 'react';
import { createStackNavigator } from '@react-navigation/stack';

import GigsHomeScreen from '../gigs/GigsHomeScreen';
import ExpertsDirectoryScreen from '../gigs/ExpertsDirectoryScreen';
import ExpertProfileScreen from '../gigs/ExpertProfileScreen';
import CategoriesScreen from '../gigs/CategoriesScreen';
import GigJobDetailScreen from '../gigs/GigJobDetailScreen';
import GigsDashboardScreen from '../gigs/GigsDashboardScreen';
import ExpertOnboardingScreen from '../gigs/ExpertOnboardingScreen';
import ExpertProfileEditorScreen from '../gigs/ExpertProfileEditorScreen';
import ClientProfileScreen from '../gigs/ClientProfileScreen';
import ReleasePaymentScreen from '../gigs/ReleasePaymentScreen';
import ReviewFormScreen from '../gigs/ReviewFormScreen';
import HowItWorksScreen from '../gigs/HowItWorksScreen';

import EscrowPaymentScreen from '../services/EscrowPaymentScreen';
import FraudReportScreen from '../services/FraudReportScreen';

// Legacy Upwork-style browse (secondary entry)
import GigsListScreen from '../services/GigsListScreen';
import CreateGigScreen from '../services/CreateGigScreen';
import ApplyGigScreen from '../services/ApplyGigScreen';

const Stack = createStackNavigator();

const screenOptions = {
  headerShown: false,
};

export default function GigsNavigator() {
  return (
    <Stack.Navigator screenOptions={screenOptions} initialRouteName="GigsHome">
      {/* Hire feature (primary) */}
      <Stack.Screen name="GigsHome" component={GigsHomeScreen} />
      <Stack.Screen name="ExpertsDirectory" component={ExpertsDirectoryScreen} />
      <Stack.Screen name="ExpertProfile" component={ExpertProfileScreen} />
      <Stack.Screen name="Categories" component={CategoriesScreen} />
      <Stack.Screen name="GigJobDetail" component={GigJobDetailScreen} />
      <Stack.Screen name="GigsDashboard" component={GigsDashboardScreen} />
      <Stack.Screen name="ExpertOnboarding" component={ExpertOnboardingScreen} />
      <Stack.Screen name="ExpertProfileEditor" component={ExpertProfileEditorScreen} />
      <Stack.Screen name="ClientProfile" component={ClientProfileScreen} />
      <Stack.Screen name="ReleasePayment" component={ReleasePaymentScreen} />
      <Stack.Screen name="ReviewForm" component={ReviewFormScreen} />
      <Stack.Screen name="HowItWorks" component={HowItWorksScreen} />

      {/* Payments & safety */}
      <Stack.Screen name="EscrowPayment" component={EscrowPaymentScreen} />
      <Stack.Screen name="FraudReport" component={FraudReportScreen} />

      {/* Legacy open-requests marketplace */}
      <Stack.Screen name="GigsList" component={GigsListScreen} />
      <Stack.Screen name="CreateGig" component={CreateGigScreen} />
      <Stack.Screen name="ApplyGig" component={ApplyGigScreen} />
      <Stack.Screen name="GigDetail" component={GigJobDetailScreen} />
      <Stack.Screen name="MyGigsHub" component={GigsDashboardScreen} />
    </Stack.Navigator>
  );
}

/**
 * Deep link / push notification routing helper.
 * Call from main App.js linking config or notification handler.
 */
export function resolveGigsNotificationRoute(notification) {
  const type = notification?.notification_type || notification?.data?.type;
  const gigId = notification?.metadata?.gig_id || notification?.data?.gig_id;
  if (!gigId) return null;
  if (['gig_application', 'gig_accepted', 'gig_completed', 'artisan_application'].includes(type)) {
    return { screen: 'GigJobDetail', params: { gigId: Number(gigId) } };
  }
  return null;
}

export const GIGS_DEEP_LINK_CONFIG = {
  screens: {
    GigsStack: {
      screens: {
        GigJobDetail: 'gig/:gigId',
        ExpertProfile: 'experts/:userId',
        GigsHome: 'hire',
        ExpertsDirectory: 'hire/experts',
        Categories: 'hire/categories',
        GigsDashboard: 'hire/bookings',
      },
    },
  },
};
