/**
 * Example Navigation Setup
 * Add these routes to your main App.js or navigation file
 */

import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { Ionicons } from '@expo/vector-icons';

// Import screens
import GigsListScreen from './services/GigsListScreen';
import CreateGigScreen from './services/CreateGigScreen';
import GigDetailScreen from './services/GigDetailScreen';
import ApplyGigScreen from './services/ApplyGigScreen';
import EscrowPaymentScreen from './services/EscrowPaymentScreen';

import JobsListScreen from './jobs/JobsListScreen';
import CreateJobScreen from './jobs/CreateJobScreen';
import JobDetailScreen from './jobs/JobDetailScreen';

import FraudReportScreen from './services/FraudReportScreen';

// Your existing screens
import HomeScreen from './screens/HomeScreen';
import ProfileScreen from './screens/ProfileScreen';
// ... other existing screens

const Stack = createStackNavigator();
const Tab = createBottomTabNavigator();

// Services Marketplace Stack
function ServicesStack() {
  return (
    <Stack.Navigator
      screenOptions={{
        headerShown: false,
      }}
    >
      <Stack.Screen name="GigsList" component={GigsListScreen} />
      <Stack.Screen name="CreateGig" component={CreateGigScreen} />
      <Stack.Screen name="GigDetail" component={GigDetailScreen} />
      <Stack.Screen name="ApplyGig" component={ApplyGigScreen} />
      <Stack.Screen name="EscrowPayment" component={EscrowPaymentScreen} />
    </Stack.Navigator>
  );
}

// Job Board Stack
function JobsStack() {
  return (
    <Stack.Navigator
      screenOptions={{
        headerShown: false,
      }}
    >
      <Stack.Screen name="JobsList" component={JobsListScreen} />
      <Stack.Screen name="CreateJob" component={CreateJobScreen} />
      <Stack.Screen name="JobDetail" component={JobDetailScreen} />
    </Stack.Navigator>
  );
}

// Main Tab Navigator
function MainTabs() {
  return (
    <Tab.Navigator
      screenOptions={{
        tabBarActiveTintColor: '#fee367',
        tabBarInactiveTintColor: '#666',
        tabBarStyle: {
          backgroundColor: '#354b32',
        },
      }}
    >
      <Tab.Screen
        name="Home"
        component={HomeScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="home" size={size} color={color} />
          ),
        }}
      />
      <Tab.Screen
        name="Services"
        component={ServicesStack}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="briefcase" size={size} color={color} />
          ),
          headerShown: false,
        }}
      />
      <Tab.Screen
        name="Jobs"
        component={JobsStack}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="business" size={size} color={color} />
          ),
          headerShown: false,
        }}
      />
      <Tab.Screen
        name="Profile"
        component={ProfileScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="person" size={size} color={color} />
          ),
        }}
      />
    </Tab.Navigator>
  );
}

// Main App Navigator
export default function AppNavigator() {
  return (
    <NavigationContainer>
      <Stack.Navigator
        screenOptions={{
          headerShown: false,
        }}
      >
        <Stack.Screen name="MainTabs" component={MainTabs} />
        <Stack.Screen name="FraudReport" component={FraudReportScreen} />
        {/* Add other modal screens here */}
      </Stack.Navigator>
    </NavigationContainer>
  );
}

/**
 * Alternative: Add to existing navigation
 * 
 * If you already have a navigation structure, just add these screens:
 * 
 * <Stack.Screen name="GigsList" component={GigsListScreen} />
 * <Stack.Screen name="CreateGig" component={CreateGigScreen} />
 * <Stack.Screen name="GigDetail" component={GigDetailScreen} />
 * <Stack.Screen name="ApplyGig" component={ApplyGigScreen} />
 * <Stack.Screen name="EscrowPayment" component={EscrowPaymentScreen} />
 * <Stack.Screen name="JobsList" component={JobsListScreen} />
 * <Stack.Screen name="CreateJob" component={CreateJobScreen} />
 * <Stack.Screen name="JobDetail" component={JobDetailScreen} />
 * <Stack.Screen name="FraudReport" component={FraudReportScreen} />
 */

