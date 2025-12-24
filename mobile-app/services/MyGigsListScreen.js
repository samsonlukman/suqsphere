import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const MyGigsListScreen = ({ route, navigation }) => {
  const { filter = 'all' } = route.params || {};
  const { token, user } = useAuth();
  const [gigs, setGigs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchGigs();
  }, [filter]);

  const fetchGigs = async () => {
    try {
      setLoading(true);
      // Use the dedicated endpoint for user's posted gigs
      const response = await axios.get(
        `${API_BASE_URL}/api/gigs/my-gigs/`,
        {
          headers: { Authorization: `Token ${token}` },
        }
      );
      let gigs = response.data || [];
      // Filter by status if needed
      if (filter !== 'all') {
        gigs = gigs.filter(g => g.status === filter);
      }
      setGigs(gigs);
    } catch (error) {
      console.error('Error fetching gigs:', error);
    } finally {
      setLoading(false);
    }
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await fetchGigs();
    setRefreshing(false);
  };

  const renderGigItem = ({ item }) => {
    const currencySymbol = item.currency?.currencyName === 'NGN' ? '₦' : item.currency?.currencyName || '';
    return (
      <TouchableOpacity
        style={styles.gigCard}
        onPress={() => navigation.navigate('GigDetail', { gigId: item.id })}
      >
        <View style={styles.gigHeader}>
          <Text style={styles.gigTitle}>{item.title}</Text>
          <View style={[styles.statusBadge, { backgroundColor: getStatusColor(item.status) }]}>
            <Text style={styles.statusText}>{item.status_display}</Text>
          </View>
        </View>
        <Text style={styles.gigDescription} numberOfLines={2}>
          {item.description}
        </Text>
        <View style={styles.gigMeta}>
          <Text style={styles.gigBudget}>
            {currencySymbol}{parseFloat(item.budget || 0).toLocaleString()}
          </Text>
          <Text style={styles.gigDeadline}>
            {new Date(item.deadline).toLocaleDateString()}
          </Text>
        </View>
        {item.applications_count > 0 && (
          <Text style={styles.applicationsCount}>
            {item.applications_count} application{item.applications_count !== 1 ? 's' : ''}
          </Text>
        )}
      </TouchableOpacity>
    );
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'open': return '#4CAF50';
      case 'in_progress': return '#2196F3';
      case 'completed': return '#9E9E9E';
      case 'cancelled': return '#F44336';
      default: return '#9E9E9E';
    }
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={BRAND_DARK_GREEN} />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()}>
          <Ionicons name="arrow-back" size={24} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>
          My Gigs {filter !== 'all' ? `(${filter.replace('_', ' ')})` : ''}
        </Text>
        <View style={{ width: 24 }} />
      </View>

      <FlatList
        data={gigs}
        renderItem={renderGigItem}
        keyExtractor={(item) => item.id.toString()}
        contentContainerStyle={styles.listContainer}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            colors={[BRAND_DARK_GREEN]}
          />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="briefcase-outline" size={64} color="#ccc" />
            <Text style={styles.emptyText}>No gigs found</Text>
          </View>
        }
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    backgroundColor: BRAND_DARK_GREEN,
    paddingTop: 50,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: BRAND_YELLOW,
  },
  listContainer: {
    padding: 12,
  },
  gigCard: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  gigHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 8,
  },
  gigTitle: {
    flex: 1,
    fontSize: 18,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginRight: 8,
  },
  statusBadge: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 12,
  },
  statusText: {
    color: '#fff',
    fontSize: 10,
    fontWeight: '600',
  },
  gigDescription: {
    fontSize: 14,
    color: '#666',
    marginBottom: 12,
    lineHeight: 20,
  },
  gigMeta: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  gigBudget: {
    fontSize: 16,
    fontWeight: 'bold',
    color: BRAND_BROWN,
  },
  gigDeadline: {
    fontSize: 14,
    color: '#666',
  },
  applicationsCount: {
    fontSize: 12,
    color: '#666',
    fontStyle: 'italic',
    marginTop: 8,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: '#f0f0f0',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 60,
  },
  emptyText: {
    fontSize: 16,
    color: '#999',
    marginTop: 16,
  },
});

export default MyGigsListScreen;

