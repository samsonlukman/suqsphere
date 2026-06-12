/**
 * Example Navigation Setup — SuqSphere Hire (Gigs) integrated
 * Add these routes to your main App.js or navigation file
 */

import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { Ionicons } from '@expo/vector-icons';

// SuqSphere Hire (primary gigs feature from handy-pros-africa)
import GigsNavigator, { GIGS_DEEP_LINK_CONFIG, resolveGigsNotificationRoute } from './navigation/GigsNavigator';

// Job board stack (unchanged)
import JobsListScreen from './jobs/JobsListScreen';
import CreateJobScreen from './jobs/CreateJobScreen';
import JobDetailScreen from './jobs/JobDetailScreen';
import MyJobsHubScreen from './jobs/MyJobsHubScreen';

import TopNavigationIcons from './components/TopNavigationIcons';
import { gigsTabBarActiveTint, gigsTabBarInactiveTint, gigsTabBarStyle } from './theme/brand';

// Your existing screens (external to this package)
// import HomeScreen from './screens/HomeScreen';
// import ProfileScreen from './screens/ProfileScreen';

const Stack = createStackNavigator();
const Tab = createBottomTabNavigator();

function JobsStack() {
  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      <Stack.Screen name="JobsList" component={JobsListScreen} />
      <Stack.Screen name="CreateJob" component={CreateJobScreen} />
      <Stack.Screen name="JobDetail" component={JobDetailScreen} />
      <Stack.Screen name="MyJobsHub" component={MyJobsHubScreen} />
    </Stack.Navigator>
  );
}

function MainTabs() {
  return (
    <Tab.Navigator
      screenOptions={{
        tabBarActiveTintColor: gigsTabBarActiveTint,
        tabBarInactiveTintColor: gigsTabBarInactiveTint,
        tabBarStyle: gigsTabBarStyle,
        headerShown: false,
      }}
    >
      {/* <Tab.Screen name="Home" component={HomeScreen} options={{ tabBarIcon: ({ color, size }) => <Ionicons name="home" size={size} color={color} /> }} /> */}
      <Tab.Screen
        name="GigsStack"
        component={GigsNavigator}
        options={{
          tabBarLabel: 'Hire',
          tabBarIcon: ({ color, size }) => <Ionicons name="briefcase" size={size} color={color} />,
        }}
      />
      <Tab.Screen
        name="JobsStack"
        component={JobsStack}
        options={{
          tabBarLabel: 'Jobs',
          tabBarIcon: ({ color, size }) => <Ionicons name="business" size={size} color={color} />,
        }}
      />
      {/* <Tab.Screen name="Profile" component={ProfileScreen} options={{ tabBarIcon: ({ color, size }) => <Ionicons name="person" size={size} color={color} /> }} /> */}
    </Tab.Navigator>
  );
}

export default function AppNavigator() {
  return (
    <NavigationContainer linking={{
      prefixes: ['https://suqsphere.com', 'suqsphere://'],
      config: GIGS_DEEP_LINK_CONFIG,
    }}>
      <Stack.Navigator screenOptions={{ headerShown: false }}>
        <Stack.Screen name="MainTabs" component={MainTabs} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}

/**
 * Push notification handler (add to your notification listener):
 *
 * const route = resolveGigsNotificationRoute(notification);
 * if (route) {
 *   navigation.navigate('GigsStack', { screen: route.screen, params: route.params });
 * }
 */

export { resolveGigsNotificationRoute, GIGS_DEEP_LINK_CONFIG, TopNavigationIcons };
