import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  Image,
  TextInput,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as DocumentPicker from 'expo-document-picker';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';
import PolicyWarningModal from '../components/PolicyWarningModal';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const JobDetailScreen = ({ route, navigation }) => {
  const { jobId } = route.params;
  const { token, user } = useAuth();
  const [job, setJob] = useState(null);
  const [loading, setLoading] = useState(true);
  const [applications, setApplications] = useState([]);
  const [showPolicyModal, setShowPolicyModal] = useState(false);
  const [coverLetter, setCoverLetter] = useState('');
  const [resume, setResume] = useState(null);
  const [useProfileAsResume, setUseProfileAsResume] = useState(false);

  useEffect(() => {
    fetchJob();
    if (user && job?.employer?.id === user.id) {
      fetchApplications();
    }
  }, [jobId, user]);

  const fetchJob = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/jobs/${jobId}/`);
      setJob(response.data);
    } catch (error) {
      console.error('Error fetching job:', error);
      Alert.alert('Error', 'Failed to load job details');
      navigation.goBack();
    } finally {
      setLoading(false);
    }
  };

  const fetchApplications = async () => {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/api/job-applications/`,
        {
          params: { job_id: jobId },
          headers: { Authorization: `Token ${token}` },
        }
      );
      setApplications(response.data);
    } catch (error) {
      console.error('Error fetching applications:', error);
    }
  };

  const pickResume = async () => {
    try {
      const result = await DocumentPicker.getDocumentAsync({
        type: 'application/pdf',
        copyToCacheDirectory: true,
      });

      if (!result.canceled && result.assets && result.assets.length > 0) {
        setResume(result.assets[0]);
        setUseProfileAsResume(false);
      }
    } catch (error) {
      console.error('Error picking resume:', error);
      Alert.alert('Error', 'Failed to pick resume');
    }
  };

  const handleApplyPress = () => {
    if (!coverLetter.trim()) {
      Alert.alert('Required', 'Please enter a cover letter');
      return;
    }
    if (!resume && !useProfileAsResume) {
      Alert.alert('Required', 'Please upload a resume or use your profile as resume');
      return;
    }
    setShowPolicyModal(true);
  };

  const handleApply = async () => {
    try {
      setLoading(true);
      const formData = new FormData();
      formData.append('job', jobId);
      formData.append('cover_letter', coverLetter.trim());
      formData.append('policy_accepted', 'true');
      formData.append('use_profile_as_resume', useProfileAsResume.toString());
      
      if (resume && !useProfileAsResume) {
        formData.append('resume', {
          uri: resume.uri,
          type: resume.mimeType || 'application/pdf',
          name: resume.name || 'resume.pdf',
        });
      }

      const response = await axios.post(
        `${API_BASE_URL}/api/job-applications/create/`,
        formData,
        {
          headers: {
            Authorization: `Token ${token}`,
            'Content-Type': 'multipart/form-data',
          },
        }
      );

      Alert.alert('Success', 'Application submitted successfully!', [
        { text: 'OK', onPress: () => navigation.goBack() },
      ]);
    } catch (error) {
      console.error('Error submitting application:', error);
      Alert.alert('Error', error.response?.data?.error || 'Failed to submit application');
    } finally {
      setLoading(false);
      setShowPolicyModal(false);
    }
  };

  const handleUpdateApplicationStatus = async (applicationId, status) => {
    try {
      await axios.post(
        `${API_BASE_URL}/api/job-applications/${applicationId}/update-status/`,
        { status },
        { headers: { Authorization: `Token ${token}` } }
      );
      Alert.alert('Success', `Application ${status.replace('_', ' ')}`);
      fetchApplications();
    } catch (error) {
      Alert.alert('Error', 'Failed to update application status');
    }
  };

  const handleCloseJob = async () => {
    Alert.alert(
      'Close Job',
      'Are you sure you want to close this job listing?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Close',
          onPress: async () => {
            try {
              await axios.post(
                `${API_BASE_URL}/api/jobs/${jobId}/close/`,
                {},
                { headers: { Authorization: `Token ${token}` } }
              );
              Alert.alert('Success', 'Job listing closed');
              fetchJob();
            } catch (error) {
              Alert.alert('Error', 'Failed to close job');
            }
          },
        },
      ]
    );
  };

  if (loading && !job) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={BRAND_DARK_GREEN} />
      </View>
    );
  }

  if (!job) return null;

  const isOwner = user && job.employer?.id === user.id;
  const canApply = !isOwner && job.is_active && !job.is_closed;
  const currencySymbol = job.salary_currency?.currencyName === 'NGN' ? '₦' : job.salary_currency?.currencyName || '';
  const salaryRange = job.salary_min && job.salary_max
    ? `${currencySymbol}${parseFloat(job.salary_min).toLocaleString()} - ${currencySymbol}${parseFloat(job.salary_max).toLocaleString()}`
    : job.salary_min
    ? `From ${currencySymbol}${parseFloat(job.salary_min).toLocaleString()}`
    : 'Negotiable';

  return (
    <View style={styles.container}>
      <ScrollView style={styles.scrollView} contentContainerStyle={styles.contentContainer}>
        <View style={styles.header}>
          <TouchableOpacity onPress={() => navigation.goBack()}>
            <Ionicons name="arrow-back" size={24} color={BRAND_YELLOW} />
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Job Details</Text>
          <View style={{ width: 24 }} />
        </View>

        <View style={styles.jobCard}>
          <View style={styles.jobHeader}>
            <View style={styles.jobTitleContainer}>
              <Text style={styles.jobTitle}>{job.job_title}</Text>
              <Text style={styles.companyName}>{job.company_name}</Text>
            </View>
            {(job.is_closed || !job.is_active) && (
              <View style={[styles.statusBadge, { backgroundColor: '#9E9E9E' }]}>
                <Text style={styles.statusText}>Closed</Text>
              </View>
            )}
          </View>

          {/* Employer Info */}
          <View style={styles.employerInfo}>
            <View style={styles.avatarPlaceholder}>
              <Ionicons name="business" size={20} color="#999" />
            </View>
            <View style={styles.employerDetails}>
              <Text style={styles.employerName}>Posted by: {job.employer?.username}</Text>
            </View>
          </View>

          {/* Job Details */}
          <View style={styles.detailsGrid}>
            <View style={styles.detailItem}>
              <Ionicons name="briefcase-outline" size={20} color={BRAND_BROWN} />
              <Text style={styles.detailValue}>{job.job_type_display}</Text>
            </View>
            <View style={styles.detailItem}>
              <Ionicons name="location-outline" size={20} color={BRAND_BROWN} />
              <Text style={styles.detailValue}>{job.location}</Text>
            </View>
            {job.category && (
              <View style={styles.detailItem}>
                <Ionicons name="pricetag-outline" size={20} color={BRAND_BROWN} />
                <Text style={styles.detailValue}>{job.category.name}</Text>
              </View>
            )}
          </View>

          {/* Salary */}
          {(job.salary_min || job.salary_max) && (
            <View style={styles.salaryBox}>
              <Ionicons name="cash-outline" size={20} color={BRAND_DARK_GREEN} />
              <Text style={styles.salaryText}>
                {salaryRange} / {job.salary_type_display}
              </Text>
            </View>
          )}

          {/* Description */}
          <Text style={styles.sectionTitle}>Job Description</Text>
          <Text style={styles.description}>{job.description}</Text>

          {/* Requirements */}
          <Text style={styles.sectionTitle}>Requirements</Text>
          <Text style={styles.description}>{job.requirements}</Text>

          {/* Policy Warning */}
          {job.policy_warning && (
            <View style={styles.warningBox}>
              <Ionicons name="warning" size={20} color="#FF6B6B" />
              <Text style={styles.warningText}>{job.policy_warning}</Text>
            </View>
          )}

          {/* Application Form (if can apply) */}
          {canApply && (
            <View style={styles.applicationForm}>
              <Text style={styles.sectionTitle}>Apply for this Job</Text>
              <Text style={styles.label}>Cover Letter *</Text>
              <TextInput
                style={[styles.input, styles.textArea]}
                placeholder="Write your cover letter..."
                value={coverLetter}
                onChangeText={setCoverLetter}
                multiline
                numberOfLines={6}
                textAlignVertical="top"
                placeholderTextColor="#999"
              />

              <Text style={styles.label}>Resume</Text>
              <View style={styles.resumeOptions}>
                <TouchableOpacity
                  style={styles.resumeButton}
                  onPress={pickResume}
                >
                  <Ionicons name="document-attach" size={20} color={BRAND_DARK_GREEN} />
                  <Text style={styles.resumeButtonText}>
                    {resume ? resume.name : 'Upload Resume (PDF)'}
                  </Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={[styles.checkboxContainer, useProfileAsResume && styles.checkboxContainerChecked]}
                  onPress={() => {
                    setUseProfileAsResume(!useProfileAsResume);
                    if (!useProfileAsResume) setResume(null);
                  }}
                >
                  <View style={[styles.checkbox, useProfileAsResume && styles.checkboxChecked]}>
                    {useProfileAsResume && <Ionicons name="checkmark" size={16} color={BRAND_YELLOW} />}
                  </View>
                  <Text style={styles.checkboxLabel}>Use my profile as resume</Text>
                </TouchableOpacity>
              </View>
            </View>
          )}

          {/* Applications Section (Owner Only) */}
          {isOwner && applications.length > 0 && (
            <>
              <Text style={styles.sectionTitle}>
                Applications ({applications.length})
              </Text>
              {applications.map((app) => (
                <View key={app.id} style={styles.applicationCard}>
                  <View style={styles.applicationHeader}>
                    <Text style={styles.applicationName}>
                      {app.applicant?.first_name} {app.applicant?.last_name}
                    </Text>
                    <View style={[styles.appStatusBadge, { backgroundColor: getAppStatusColor(app.status) }]}>
                      <Text style={styles.appStatusText}>{app.status_display}</Text>
                    </View>
                  </View>
                  <Text style={styles.applicationEmail}>@{app.applicant?.username}</Text>
                  <Text style={styles.applicationCoverLetter} numberOfLines={3}>
                    {app.cover_letter}
                  </Text>
                  {app.resume_url && (
                    <TouchableOpacity style={styles.resumeLink}>
                      <Ionicons name="document" size={16} color={BRAND_DARK_GREEN} />
                      <Text style={styles.resumeLinkText}>View Resume</Text>
                    </TouchableOpacity>
                  )}
                  {app.use_profile_as_resume && (
                    <Text style={styles.profileResumeText}>Using profile as resume</Text>
                  )}
                  {app.status === 'pending' && (
                    <View style={styles.applicationActions}>
                      <TouchableOpacity
                        style={[styles.actionButton, styles.shortlistButton]}
                        onPress={() => handleUpdateApplicationStatus(app.id, 'shortlisted')}
                      >
                        <Text style={styles.actionButtonText}>Shortlist</Text>
                      </TouchableOpacity>
                      <TouchableOpacity
                        style={[styles.actionButton, styles.rejectButton]}
                        onPress={() => handleUpdateApplicationStatus(app.id, 'rejected')}
                      >
                        <Text style={styles.rejectButtonText}>Reject</Text>
                      </TouchableOpacity>
                    </View>
                  )}
                </View>
              ))}
            </>
          )}
        </View>
      </ScrollView>

      {/* Action Buttons */}
      <View style={styles.actionBar}>
        {canApply && (
          <TouchableOpacity
            style={styles.applyButton}
            onPress={handleApplyPress}
          >
            <Ionicons name="send" size={20} color={BRAND_YELLOW} />
            <Text style={styles.applyButtonText}>Apply for this Job</Text>
          </TouchableOpacity>
        )}
        {isOwner && job.is_active && !job.is_closed && (
          <TouchableOpacity
            style={styles.closeButton}
            onPress={handleCloseJob}
          >
            <Ionicons name="close-circle" size={20} color="#fff" />
            <Text style={styles.closeButtonText}>Close Job</Text>
          </TouchableOpacity>
        )}
      </View>

      {/* Policy Modal */}
      <PolicyWarningModal
        visible={showPolicyModal}
        onAccept={handleApply}
        onCancel={() => setShowPolicyModal(false)}
        policyType="job_application"
      />
    </View>
  );
};

const getAppStatusColor = (status) => {
  switch (status) {
    case 'pending': return '#FF9800';
    case 'reviewing': return '#2196F3';
    case 'shortlisted': return '#4CAF50';
    case 'rejected': return '#F44336';
    default: return '#9E9E9E';
  }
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
  scrollView: {
    flex: 1,
  },
  contentContainer: {
    paddingBottom: 100,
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
  jobCard: {
    backgroundColor: '#fff',
    margin: 16,
    borderRadius: 12,
    padding: 16,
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
    marginBottom: 16,
  },
  jobTitleContainer: {
    flex: 1,
  },
  jobTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginBottom: 4,
  },
  companyName: {
    fontSize: 18,
    color: BRAND_BROWN,
    fontWeight: '600',
  },
  statusBadge: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 12,
  },
  statusText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: '600',
  },
  employerInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 20,
    paddingBottom: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#f0f0f0',
  },
  avatarPlaceholder: {
    width: 50,
    height: 50,
    borderRadius: 25,
    backgroundColor: '#f0f0f0',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  employerDetails: {
    flex: 1,
  },
  employerName: {
    fontSize: 14,
    color: '#666',
  },
  detailsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 16,
    gap: 12,
  },
  detailItem: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#f9f9f9',
    padding: 8,
    borderRadius: 6,
    gap: 6,
  },
  detailValue: {
    fontSize: 14,
    fontWeight: '500',
    color: BRAND_BROWN,
  },
  salaryBox: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#E8F5E9',
    padding: 12,
    borderRadius: 8,
    marginBottom: 16,
  },
  salaryText: {
    marginLeft: 8,
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginTop: 16,
    marginBottom: 8,
  },
  description: {
    fontSize: 16,
    color: '#333',
    lineHeight: 24,
    marginBottom: 16,
  },
  warningBox: {
    flexDirection: 'row',
    backgroundColor: '#FFF3CD',
    padding: 12,
    borderRadius: 8,
    marginVertical: 16,
    borderLeftWidth: 4,
    borderLeftColor: '#FF6B6B',
  },
  warningText: {
    flex: 1,
    marginLeft: 8,
    fontSize: 13,
    color: '#856404',
    lineHeight: 18,
  },
  applicationForm: {
    marginTop: 16,
    padding: 16,
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
  },
  label: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
    marginBottom: 8,
    marginTop: 12,
  },
  input: {
    backgroundColor: '#fff',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    color: '#333',
    borderWidth: 1,
    borderColor: '#ddd',
  },
  textArea: {
    height: 120,
    paddingTop: 12,
  },
  resumeOptions: {
    marginTop: 8,
  },
  resumeButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#fff',
    padding: 12,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ddd',
    marginBottom: 12,
    gap: 8,
  },
  resumeButtonText: {
    fontSize: 14,
    color: BRAND_DARK_GREEN,
    fontWeight: '500',
  },
  checkboxContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 12,
    backgroundColor: '#fff',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ddd',
  },
  checkboxContainerChecked: {
    backgroundColor: '#E8F5E9',
    borderColor: BRAND_DARK_GREEN,
  },
  checkbox: {
    width: 24,
    height: 24,
    borderWidth: 2,
    borderColor: BRAND_DARK_GREEN,
    borderRadius: 4,
    marginRight: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  checkboxChecked: {
    backgroundColor: BRAND_DARK_GREEN,
  },
  checkboxLabel: {
    flex: 1,
    fontSize: 14,
    color: '#333',
  },
  applicationCard: {
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
    padding: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#e0e0e0',
  },
  applicationHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
  },
  applicationName: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
  },
  appStatusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
  },
  appStatusText: {
    color: '#fff',
    fontSize: 10,
    fontWeight: '600',
  },
  applicationEmail: {
    fontSize: 12,
    color: '#666',
    marginBottom: 8,
  },
  applicationCoverLetter: {
    fontSize: 14,
    color: '#666',
    marginBottom: 8,
    lineHeight: 20,
  },
  resumeLink: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
    gap: 6,
  },
  resumeLinkText: {
    fontSize: 14,
    color: BRAND_DARK_GREEN,
    fontWeight: '500',
  },
  profileResumeText: {
    fontSize: 12,
    color: '#666',
    fontStyle: 'italic',
    marginBottom: 8,
  },
  applicationActions: {
    flexDirection: 'row',
    gap: 8,
    marginTop: 8,
  },
  actionButton: {
    flex: 1,
    padding: 10,
    borderRadius: 6,
    alignItems: 'center',
  },
  shortlistButton: {
    backgroundColor: BRAND_DARK_GREEN,
  },
  actionButtonText: {
    color: BRAND_YELLOW,
    fontWeight: '600',
  },
  rejectButton: {
    backgroundColor: '#f0f0f0',
  },
  rejectButtonText: {
    color: '#666',
    fontWeight: '600',
  },
  actionBar: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: '#fff',
    padding: 16,
    borderTopWidth: 1,
    borderTopColor: '#e0e0e0',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 5,
  },
  applyButton: {
    backgroundColor: BRAND_DARK_GREEN,
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 16,
    borderRadius: 8,
    gap: 8,
  },
  applyButtonText: {
    color: BRAND_YELLOW,
    fontSize: 16,
    fontWeight: 'bold',
  },
  closeButton: {
    backgroundColor: '#9E9E9E',
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 16,
    borderRadius: 8,
    gap: 8,
  },
  closeButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
});

export default JobDetailScreen;

