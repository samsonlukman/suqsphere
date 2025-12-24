import { useState, useEffect } from 'react';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';

/**
 * Custom hook to fetch and manage CSRF token
 * CSRF token is required for POST/PUT/PATCH/DELETE requests
 * @returns {string|null} CSRF token or null if not available
 */
const useCsrfToken = () => {
  const [csrfToken, setCsrfToken] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCsrfToken = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/api/get-csrf-token/`);
        if (response.data && response.data.csrf_token) {
          setCsrfToken(response.data.csrf_token);
        }
      } catch (error) {
        console.error('Error fetching CSRF token:', error);
        // Set to null if fetch fails - some endpoints may not require CSRF
        setCsrfToken(null);
      } finally {
        setLoading(false);
      }
    };

    fetchCsrfToken();
  }, []);

  return { csrfToken, loading };
};

export default useCsrfToken;


