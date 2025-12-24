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

const MyJobsHubScreen = ({ navigation }) => {
  const { token, user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [myJobs, setMyJobs] = useState([]);
  const [myApplications, setMyApplications] = useState([]);
  const [stats, setStats] = useState({
    posted: 0,
    active: 0,
    closed: 0,
    applications: 0,
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      await Promise.all([
        fetchMyJobs(),
        fetchMyApplications(),
      ]);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchMyJobs = async () => {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/api/jobs/`,
        {
          params: { employer_id: user?.id },
          headers: { Authorization: `Token ${token}` },
        }
      );
      const jobs = response.data || [];
      setMyJobs(jobs);
      setStats(prev => ({
        ...prev,
        posted: jobs.length,
        active: jobs.filter(j => j.is_active && !j.is_closed).length,
        closed: jobs.filter(j => j.is_closed || !j.is_active).length,
      }));
    } catch (error) {
      console.error('Error fetching my jobs:', error);
    }
  };

  const fetchMyApplications = async () => {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/api/job-applications/`,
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

  const renderJobItem = ({ item }) => {
    const currencySymbol = item.salary_currency?.currencyName === 'NGN' ? '₦' : item.salary_currency?.currencyName || '';
    const salaryRange = item.salary_min && item.salary_max
      ? `${currencySymbol}${parseFloat(item.salary_min).toLocaleString()} - ${currencySymbol}${parseFloat(item.salary_max).toLocaleString()}`
      : item.salary_min
      ? `From ${currencySymbol}${parseFloat(item.salary_min).toLocaleString()}`
      : 'Negotiable';

    return (
      <TouchableOpacity
        style={styles.jobCard}
        onPress={() => navigation.navigate('JobDetail', { jobId: item.id })}
      >
        <View style={styles.jobHeader}>
          <Text style={styles.jobTitle} numberOfLines={1}>{item.job_title}</Text>
          {(item.is_closed || !item.is_active) && (
            <View style={[styles.statusBadge, { backgroundColor: '#9E9E9E' }]}>
              <Text style={styles.statusText}>Closed</Text>
            </View>
          )}
        </View>
        <Text style={styles.companyName}>{item.company_name}</Text>
        {(item.salary_min || item.salary_max) && (
          <Text style={styles.salary}>{salaryRange}</Text>
        )}
        {item.applications_count > 0 && (
          <Text style={styles.applicationsCount}>
            {item.applications_count} application{item.applications_count !== 1 ? 's' : ''}
          </Text>
        )}
      </TouchableOpacity>
    );
  };

  const renderApplicationItem = ({ item }) => {
    return (
      <TouchableOpacity
        style={styles.applicationCard}
        onPress={() => navigation.navigate('JobDetail', { jobId: item.job?.id })}
      >
        <Text style={styles.applicationJobTitle}>{item.job?.job_title}</Text>
        <Text style={styles.applicationCompany}>{item.job?.company_name}</Text>
        <View style={styles.applicationMeta}>
          <Text style={styles.applicationStatus}>Status: {item.status_display}</Text>
        </View>
      </TouchableOpacity>
    );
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
        <Text style={styles.headerTitle}>My Jobs</Text>
        <TouchableOpacity onPress={() => navigation.navigate('CreateJob')}>
          <Ionicons name="add-circle" size={28} color={BRAND_YELLOW} />
        </TouchableOpacity>
      </View>

      {/* Stats Cards */}
      <View style={styles.statsContainer}>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyJobsList', { filter: 'all' })}
        >
          <Text style={styles.statNumber}>{stats.posted}</Text>
          <Text style={styles.statLabel}>Posted Jobs</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyJobsList', { filter: 'active' })}
        >
          <Text style={styles.statNumber}>{stats.active}</Text>
          <Text style={styles.statLabel}>Active</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyJobsList', { filter: 'closed' })}
        >
          <Text style={styles.statNumber}>{stats.closed}</Text>
          <Text style={styles.statLabel}>Closed</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.statCard}
          onPress={() => navigation.navigate('MyJobApplications')}
        >
          <Text style={styles.statNumber}>{stats.applications}</Text>
          <Text style={styles.statLabel}>My Applications</Text>
        </TouchableOpacity>
      </View>

      {/* Quick Actions */}
      <View style={styles.quickActions}>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => navigation.navigate('CreateJob')}
        >
          <Ionicons name="add-circle-outline" size={24} color={BRAND_YELLOW} />
          <Text style={styles.actionButtonText}>Post New Job</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => navigation.navigate('JobsList')}
        >
          <Ionicons name="search-outline" size={24} color={BRAND_YELLOW} />
          <Text style={styles.actionButtonText}>Browse Jobs</Text>
        </TouchableOpacity>
      </View>

      {/* Recent Jobs */}
      {myJobs.length > 0 && (
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>My Recent Jobs</Text>
            <TouchableOpacity onPress={() => navigation.navigate('MyJobsList', { filter: 'all' })}>
              <Text style={styles.seeAllText}>See All</Text>
            </TouchableOpacity>
          </View>
          <FlatList
            data={myJobs.slice(0, 5)}
            renderItem={renderJobItem}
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
            <TouchableOpacity onPress={() => navigation.navigate('MyJobApplications')}>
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
      {myJobs.length === 0 && myApplications.length === 0 && (
        <View style={styles.emptyContainer}>
          <Ionicons name="briefcase-outline" size={64} color="#ccc" />
          <Text style={styles.emptyText}>You haven't posted any jobs yet</Text>
          <TouchableOpacity
            style={styles.emptyButton}
            onPress={() => navigation.navigate('CreateJob')}
          >
            <Text style={styles.emptyButtonText}>Post Your First Job</Text>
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
  jobCard: {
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
  jobHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  jobTitle: {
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
  companyName: {
    fontSize: 14,
    color: '#666',
    marginBottom: 4,
  },
  salary: {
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
  applicationJobTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
    marginBottom: 4,
  },
  applicationCompany: {
    fontSize: 14,
    color: '#666',
    marginBottom: 8,
  },
  applicationMeta: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  applicationStatus: {
    fontSize: 14,
    color: BRAND_BROWN,
    fontWeight: '500',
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

export default MyJobsHubScreen;

