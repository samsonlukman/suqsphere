import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  RefreshControl,
  ActivityIndicator,
  TextInput,
  Modal,
  ScrollView,
  Alert,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const JobsListScreen = ({ navigation }) => {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterModalVisible, setFilterModalVisible] = useState(false);
  const [jobTypeFilter, setJobTypeFilter] = useState(null);
  const { token } = useAuth();

  useEffect(() => {
    fetchJobs();
    fetchCategories();
  }, [selectedCategory, jobTypeFilter, searchQuery]);

  const fetchCategories = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/job-categories/`);
      setCategories(response.data);
    } catch (error) {
      console.error('Error fetching categories:', error);
    }
  };

  const fetchJobs = async () => {
    try {
      setLoading(true);
      const params = {};
      if (selectedCategory) params.category = selectedCategory;
      if (jobTypeFilter) params.job_type = jobTypeFilter;
      if (searchQuery) params.search = searchQuery;

      const response = await axios.get(`${API_BASE_URL}/api/jobs/`, { params });
      setJobs(response.data);
    } catch (error) {
      console.error('Error fetching jobs:', error);
      // Alert.alert('Error', 'Failed to load jobs');
    } finally {
      setLoading(false);
    }
  };

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    fetchJobs().then(() => setRefreshing(false));
  }, []);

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
          <View style={styles.jobTitleContainer}>
            <Text style={styles.jobTitle}>{item.job_title}</Text>
            <Text style={styles.companyName}>{item.company_name}</Text>
          </View>
          {!item.is_active || item.is_closed ? (
            <View style={[styles.statusBadge, { backgroundColor: '#9E9E9E' }]}>
              <Text style={styles.statusText}>Closed</Text>
            </View>
          ) : null}
        </View>

        <View style={styles.jobMeta}>
          <View style={styles.metaItem}>
            <Ionicons name="briefcase-outline" size={16} color={BRAND_BROWN} />
            <Text style={styles.metaText}>{item.job_type_display}</Text>
          </View>
          <View style={styles.metaItem}>
            <Ionicons name="location-outline" size={16} color={BRAND_BROWN} />
            <Text style={styles.metaText}>{item.location}</Text>
          </View>
          {item.category && (
            <View style={styles.metaItem}>
              <Ionicons name="pricetag-outline" size={16} color={BRAND_BROWN} />
              <Text style={styles.metaText}>{item.category.name}</Text>
            </View>
          )}
        </View>

        {(item.salary_min || item.salary_max) && (
          <View style={styles.salaryContainer}>
            <Ionicons name="cash-outline" size={16} color={BRAND_DARK_GREEN} />
            <Text style={styles.salaryText}>{salaryRange} / {item.salary_type_display}</Text>
          </View>
        )}

        <Text style={styles.jobDescription} numberOfLines={2}>
          {item.description}
        </Text>

        {item.applications_count > 0 && (
          <View style={styles.applicationsBadge}>
            <Text style={styles.applicationsText}>
              {item.applications_count} application{item.applications_count !== 1 ? 's' : ''}
            </Text>
          </View>
        )}
      </TouchableOpacity>
    );
  };

  if (loading && jobs.length === 0) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={BRAND_DARK_GREEN} />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Job Board</Text>
        <TouchableOpacity
          style={styles.addButton}
          onPress={() => navigation.navigate('CreateJob')}
        >
          <Ionicons name="add-circle" size={28} color={BRAND_YELLOW} />
        </TouchableOpacity>
      </View>

      {/* Search Bar */}
      <View style={styles.searchContainer}>
        <TextInput
          style={styles.searchInput}
          placeholder="Search jobs..."
          value={searchQuery}
          onChangeText={setSearchQuery}
          placeholderTextColor="#999"
        />
        <TouchableOpacity
          style={styles.filterButton}
          onPress={() => setFilterModalVisible(true)}
        >
          <Ionicons name="filter" size={24} color={BRAND_DARK_GREEN} />
        </TouchableOpacity>
      </View>

      {/* Category Filter */}
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        style={styles.categoryScroll}
        contentContainerStyle={styles.categoryContainer}
      >
        <TouchableOpacity
          style={[
            styles.categoryChip,
            !selectedCategory && styles.categoryChipActive,
          ]}
          onPress={() => setSelectedCategory(null)}
        >
          <Text
            style={[
              styles.categoryChipText,
              !selectedCategory && styles.categoryChipTextActive,
            ]}
          >
            All
          </Text>
        </TouchableOpacity>
        {categories.map((category) => (
          <TouchableOpacity
            key={category.id}
            style={[
              styles.categoryChip,
              selectedCategory === category.id && styles.categoryChipActive,
            ]}
            onPress={() => setSelectedCategory(category.id)}
          >
            <Text
              style={[
                styles.categoryChipText,
                selectedCategory === category.id && styles.categoryChipTextActive,
              ]}
            >
              {category.name}
            </Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      {/* Jobs List */}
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

      {/* Filter Modal */}
      <Modal
        visible={filterModalVisible}
        transparent={true}
        animationType="slide"
        onRequestClose={() => setFilterModalVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Filter Jobs</Text>
              <TouchableOpacity onPress={() => setFilterModalVisible(false)}>
                <Ionicons name="close" size={28} color={BRAND_DARK_GREEN} />
              </TouchableOpacity>
            </View>

            <Text style={styles.filterLabel}>Job Type</Text>
            {['full_time', 'part_time', 'contract', 'internship', 'remote'].map((type) => (
              <TouchableOpacity
                key={type}
                style={styles.filterOption}
                onPress={() => {
                  setJobTypeFilter(jobTypeFilter === type ? null : type);
                  setFilterModalVisible(false);
                }}
              >
                <Text style={styles.filterOptionText}>{type.replace('_', ' ').toUpperCase()}</Text>
                {jobTypeFilter === type && (
                  <Ionicons name="checkmark" size={20} color={BRAND_DARK_GREEN} />
                )}
              </TouchableOpacity>
            ))}
          </View>
        </View>
      </Modal>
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
    fontSize: 24,
    fontWeight: 'bold',
    color: BRAND_YELLOW,
  },
  addButton: {
    padding: 4,
  },
  searchContainer: {
    flexDirection: 'row',
    padding: 12,
    backgroundColor: '#fff',
    alignItems: 'center',
  },
  searchInput: {
    flex: 1,
    height: 40,
    backgroundColor: '#f0f0f0',
    borderRadius: 20,
    paddingHorizontal: 16,
    marginRight: 8,
    color: '#333',
  },
  filterButton: {
    padding: 8,
  },
  categoryScroll: {
    maxHeight: 50,
    backgroundColor: '#fff',
  },
  categoryContainer: {
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  categoryChip: {
    paddingHorizontal: 16,
    paddingVertical: 6,
    borderRadius: 16,
    backgroundColor: '#f0f0f0',
    marginRight: 8,
  },
  categoryChipActive: {
    backgroundColor: BRAND_DARK_GREEN,
  },
  categoryChipText: {
    color: '#666',
    fontSize: 14,
  },
  categoryChipTextActive: {
    color: BRAND_YELLOW,
    fontWeight: '600',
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
  jobTitleContainer: {
    flex: 1,
  },
  jobTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginBottom: 4,
  },
  companyName: {
    fontSize: 14,
    color: '#666',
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
  jobMeta: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 8,
  },
  metaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    marginRight: 16,
    marginBottom: 4,
  },
  metaText: {
    marginLeft: 4,
    fontSize: 14,
    color: BRAND_BROWN,
    fontWeight: '500',
  },
  salaryContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
    padding: 8,
    backgroundColor: '#E8F5E9',
    borderRadius: 6,
  },
  salaryText: {
    marginLeft: 6,
    fontSize: 14,
    color: BRAND_DARK_GREEN,
    fontWeight: '600',
  },
  jobDescription: {
    fontSize: 14,
    color: '#666',
    marginBottom: 8,
    lineHeight: 20,
  },
  applicationsBadge: {
    marginTop: 8,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: '#f0f0f0',
  },
  applicationsText: {
    fontSize: 12,
    color: '#666',
    fontStyle: 'italic',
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
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: '#fff',
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    padding: 20,
    maxHeight: '70%',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 20,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
  },
  filterLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
    marginBottom: 12,
  },
  filterOption: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#f0f0f0',
  },
  filterOptionText: {
    fontSize: 16,
    color: '#333',
  },
});

export default JobsListScreen;

