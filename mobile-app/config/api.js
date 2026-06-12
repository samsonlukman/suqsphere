// API Configuration
// Update this with your actual API base URL

// Base site URL — API paths include `/api/` (e.g. `${API_BASE_URL}/api/gigs/`).
export const API_BASE_URL = 'https://suqsphere.com';
// Local dev: 'http://YOUR_IP:8000'

// Helper function to get auth token from storage
export const getAuthToken = async () => {
  // Implement based on your auth storage method
  // Example with AsyncStorage:
  // import AsyncStorage from '@react-native-async-storage/async-storage';
  // return await AsyncStorage.getItem('authToken');
  return null;
};

