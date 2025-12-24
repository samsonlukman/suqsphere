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

const MyJobsListScreen = ({ route, navigation }) => {
  const { filter = 'all' } = route.params || {};
  const { token, user } = useAuth();
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchJobs();
  }, [filter]);

  const fetchJobs = async () => {
    try {
      setLoading(true);
      const params = { employer_id: user?.id };
      if (filter === 'active') {
        params.is_active = true;
        params.is_closed = false;
      } else if (filter === 'closed') {
        params.is_closed = true;
      }

      const response = await axios.get(
        `${API_BASE_URL}/api/jobs/`,
        {
          params,
          headers: { Authorization: `Token ${token}` },
        }
      );
      setJobs(response.data || []);
    } catch (error) {
      console.error('Error fetching jobs:', error);
    } finally {
      setLoading(false);
    }
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await fetchJobs();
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
          <Text style={styles.jobTitle}>{item.job_title}</Text>
          {(item.is_closed || !item.is_active) && (
            <View style={[styles.statusBadge, { backgroundColor: '#9E9E9E' }]}>
              <Text style={styles.statusText}>Closed</Text>
            </View>
          )}
        </View>
        <Text style={styles.companyName}>{item.company_name}</Text>
        <Text style={styles.jobDescription} numberOfLines={2}>
          {item.description}
        </Text>
        <View style={styles.jobMeta}>
          <Text style={styles.jobType}>{item.job_type_display}</Text>
          <Text style={styles.location}>{item.location}</Text>
        </View>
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
          My Jobs {filter !== 'all' ? `(${filter})` : ''}
        </Text>
        <View style={{ width: 24 }} />
      </View>

      <FlatList
        data={jobs}
        renderItem={renderJobItem}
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
            <Text style={styles.emptyText}>No jobs found</Text>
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
    alignItems: 'flex-start',
    marginBottom: 8,
  },
  jobTitle: {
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
  companyName: {
    fontSize: 14,
    color: '#666',
    marginBottom: 8,
  },
  jobDescription: {
    fontSize: 14,
    color: '#666',
    marginBottom: 12,
    lineHeight: 20,
  },
  jobMeta: {
    flexDirection: 'row',
    gap: 16,
    marginBottom: 8,
  },
  jobType: {
    fontSize: 14,
    color: BRAND_BROWN,
    fontWeight: '500',
  },
  location: {
    fontSize: 14,
    color: BRAND_BROWN,
    fontWeight: '500',
  },
  salary: {
    fontSize: 16,
    fontWeight: 'bold',
    color: BRAND_BROWN,
    marginBottom: 8,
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

export default MyJobsListScreen;

