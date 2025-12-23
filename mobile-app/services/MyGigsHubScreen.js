import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  FlatList,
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

const MyGigsHubScreen = ({ navigation }) => {
  const { token, user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [myGigs, setMyGigs] = useState([]);
  const [myApplications, setMyApplications] = useState([]);
  const [stats, setStats] = useState({
    posted: 0,
    in_progress: 0,
    completed: 0,
    applications: 0,
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      await Promise.all([
        fetchMyGigs(),
        fetchMyApplications(),
      ]);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchMyGigs = async () => {
    try {
      // Use the dedicated endpoint for user's posted gigs
      const response = await axios.get(
        `${API_BASE_URL}/api/gigs/my-gigs/`,
        {
          headers: { Authorization: `Token ${token}` },
        }
      );
      const gigs = response.data || [];
      setMyGigs(gigs);
      setStats(prev => ({
        ...prev,
        posted: gigs.length,
        in_progress: gigs.filter(g => g.status === 'in_progress').length,
        completed: gigs.filter(g => g.status === 'completed').length,
      }));
    } catch (error) {
      console.error('Error fetching my gigs:', error);
    }
  };

  const fetchMyApplications = async () => {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/api/gig-applications/`,
        {
          headers: { Authorization: `Token ${token}` },
        }
      );
      const applications = response.data || [];
      setMyApplications(applications);
      setStats(prev => ({
        ...prev,
        applications: applications.length,
      }));
    } catch (error) {
      console.error('Error fetching my applications:', error);
    }
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await fetchData();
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
          <Text style={styles.gigTitle} numberOfLines={1}>{item.title}</Text>
          <View style={[styles.statusBadge, { backgroundColor: getStatusColor(item.status) }]}>
            <Text style={styles.statusText}>{item.status_display}</Text>
          </View>
        </View>
        <Text style={styles.gigBudget}>
          Budget: {currencySymbol}{parseFloat(item.budget || 0).toLocaleString()}
        </Text>
        {item.applications_count > 0 && (
          <Text style={styles.applicationsCount}>
            {item.applications_count} application{item.applications_count !== 1 ? 's' : ''}
          </Text>
        )}
      </TouchableOpacity>
    );
  };

  const renderApplicationItem = ({ item }) => {
    const currencySymbol = item.gig?.currency?.currencyName === 'NGN' ? '₦' : item.gig?.currency?.currencyName || '';
    return (
      <TouchableOpacity
        style={styles.applicationCard}
        onPress={() => navigation.navigate('GigDetail', { gigId: item.gig?.id })}
      >
        <Text style={styles.applicationGigTitle}>{item.gig?.title}</Text>
        <View style={styles.applicationMeta}>
          <Text style={styles.applicationPrice}>
            Proposed: {currencySymbol}{parseFloat(item.proposed_price || 0).toLocaleString()}
          </Text>
          <View style={[styles.appStatusBadge, { backgroundColor: getAppStatusColor(item.status) }]}>
            <Text style={styles.appStatusText}>{item.status_display}</Text>
          </View>
        </View>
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

  const getAppStatusColor = (status) => {
    switch (status) {
      case 'pending': return '#FF9800';
      case 'accepted': return '#4CAF50';
      case 'rejected': return '#F44336';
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
    <ScrollView
      style={styles.container}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[BRAND_DARK_GREEN]} />
      }
    >
      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()}>
          <Ionicons name="arrow-back" size={24} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>My Gigs</Text>
        <TouchableOpacity onPress={() => navigation.navigate('CreateGig')}>
          <Ionicons name="add-circle" size={28} color={BRAND_YELLOW} />
        </TouchableOpacity>
      </View>

      {/* Stats Cards */}
      <View style={styles.statsContainer}>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyGigsList', { filter: 'all' })}
        >
          <Text style={styles.statNumber}>{stats.posted}</Text>
          <Text style={styles.statLabel}>Posted Gigs</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyGigsList', { filter: 'in_progress' })}
        >
          <Text style={styles.statNumber}>{stats.in_progress}</Text>
          <Text style={styles.statLabel}>In Progress</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyGigsList', { filter: 'completed' })}
        >
          <Text style={styles.statNumber}>{stats.completed}</Text>
          <Text style={styles.statLabel}>Completed</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyGigApplications')}
        >
          <Text style={styles.statNumber}>{stats.applications}</Text>
          <Text style={styles.statLabel}>My Applications</Text>
        </TouchableOpacity>
      </View>

      {/* Quick Actions */}
      <View style={styles.quickActions}>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => navigation.navigate('CreateGig')}
        >
          <Ionicons name="add-circle-outline" size={24} color={BRAND_YELLOW} />
          <Text style={styles.actionButtonText}>Post New Gig</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => navigation.navigate('GigsList')}
        >
          <Ionicons name="search-outline" size={24} color={BRAND_YELLOW} />
          <Text style={styles.actionButtonText}>Browse Gigs</Text>
        </TouchableOpacity>
      </View>

      {/* Recent Gigs */}
      {myGigs.length > 0 && (
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>My Recent Gigs</Text>
            <TouchableOpacity onPress={() => navigation.navigate('MyGigsList', { filter: 'all' })}>
              <Text style={styles.seeAllText}>See All</Text>
            </TouchableOpacity>
          </View>
          <FlatList
            data={myGigs.slice(0, 5)}
            renderItem={renderGigItem}
            keyExtractor={(item) => item.id.toString()}
            scrollEnabled={false}
          />
        </View>
      )}

      {/* Recent Applications */}
      {myApplications.length > 0 && (
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>My Recent Applications</Text>
            <TouchableOpacity onPress={() => navigation.navigate('MyGigApplications')}>
              <Text style={styles.seeAllText}>See All</Text>
            </TouchableOpacity>
          </View>
          <FlatList
            data={myApplications.slice(0, 5)}
            renderItem={renderApplicationItem}
            keyExtractor={(item) => item.id.toString()}
            scrollEnabled={false}
          />
        </View>
      )}

      {/* Empty State */}
      {myGigs.length === 0 && myApplications.length === 0 && (
        <View style={styles.emptyContainer}>
          <Ionicons name="briefcase-outline" size={64} color="#ccc" />
          <Text style={styles.emptyText}>You haven't posted any gigs yet</Text>
          <TouchableOpacity
            style={styles.emptyButton}
            onPress={() => navigation.navigate('CreateGig')}
          >
            <Text style={styles.emptyButtonText}>Post Your First Gig</Text>
          </TouchableOpacity>
        </View>
      )}
    </ScrollView>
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
    fontSize: 24,
    fontWeight: 'bold',
    color: BRAND_YELLOW,
  },
  statsContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    padding: 12,
    gap: 12,
  },
  statCard: {
    flex: 1,
    minWidth: '45%',
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  statNumber: {
    fontSize: 32,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
    textAlign: 'center',
  },
  quickActions: {
    flexDirection: 'row',
    padding: 16,
    gap: 12,
  },
  actionButton: {
    flex: 1,
    backgroundColor: BRAND_DARK_GREEN,
    borderRadius: 12,
    padding: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  actionButtonText: {
    color: BRAND_YELLOW,
    fontSize: 16,
    fontWeight: '600',
  },
  section: {
    padding: 16,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
  },
  seeAllText: {
    fontSize: 14,
    color: BRAND_BROWN,
    fontWeight: '600',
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
    alignItems: 'center',
    marginBottom: 8,
  },
  gigTitle: {
    flex: 1,
    fontSize: 16,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginRight: 8,
  },
  statusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
  },
  statusText: {
    color: '#fff',
    fontSize: 10,
    fontWeight: '600',
  },
  gigBudget: {
    fontSize: 14,
    color: BRAND_BROWN,
    fontWeight: '600',
  },
  applicationsCount: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  applicationCard: {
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
  applicationGigTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
    marginBottom: 8,
  },
  applicationMeta: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  applicationPrice: {
    fontSize: 14,
    color: BRAND_BROWN,
    fontWeight: '500',
  },
  appStatusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
  },
  appStatusText: {
    color: '#fff',
    fontSize: 10,
    fontWeight: '600',
  },
  emptyContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 60,
  },
  emptyText: {
    fontSize: 16,
    color: '#999',
    marginTop: 16,
    marginBottom: 24,
  },
  emptyButton: {
    backgroundColor: BRAND_DARK_GREEN,
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  emptyButtonText: {
    color: BRAND_YELLOW,
    fontSize: 16,
    fontWeight: '600',
  },
});

export default MyGigsHubScreen;

