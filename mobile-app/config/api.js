// API Configuration
// Update this with your actual API base URL

export const API_BASE_URL = 'https://suqsphere.com/api'; // or your local development URL: 'http://your-ip:8000/api'

// Helper function to get auth token from storage
export const getAuthToken = async () => {
  // Implement based on your auth storage method
  // Example with AsyncStorage:
  // import AsyncStorage from '@react-native-async-storage/async-storage';
  // return await AsyncStorage.getItem('authToken');
  return null;
};

