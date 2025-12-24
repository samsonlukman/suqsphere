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
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';
import PolicyWarningModal from '../components/PolicyWarningModal';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const GigDetailScreen = ({ route, navigation }) => {
  const { gigId } = route.params;
  const { token, user } = useAuth();
  const [gig, setGig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [applications, setApplications] = useState([]);
  const [showPolicyModal, setShowPolicyModal] = useState(false);
  const [pendingAction, setPendingAction] = useState(null);

  useEffect(() => {
    fetchGig();
    if (user && gig?.client?.id === user.id) {
      fetchApplications();
    }
  }, [gigId, user]);

  const fetchGig = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/gigs/${gigId}/`);
      setGig(response.data);
    } catch (error) {
      console.error('Error fetching gig:', error);
      Alert.alert('Error', 'Failed to load gig details');
      navigation.goBack();
    } finally {
      setLoading(false);
    }
  };

  const fetchApplications = async () => {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/api/gig-applications/`,
        {
          params: { gig_id: gigId },
          headers: { Authorization: `Token ${token}` },
        }
      );
      setApplications(response.data);
    } catch (error) {
      console.error('Error fetching applications:', error);
    }
  };

  const handleApplyPress = () => {
    setPendingAction('apply');
    setShowPolicyModal(true);
  };

  const handleAcceptApplication = (applicationId) => {
    setPendingAction(() => () => acceptApplication(applicationId));
    setShowPolicyModal(true);
  };

  const acceptApplication = async (applicationId) => {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/api/gig-applications/${applicationId}/accept/`,
        { policy_accepted: true },
        {
          headers: { Authorization: `Token ${token}` },
        }
      );
      Alert.alert('Success', 'Application accepted!');
      fetchGig();
      fetchApplications();
    } catch (error) {
      Alert.alert('Error', error.response?.data?.error || 'Failed to accept application');
    }
  };

  const handleRejectApplication = async (applicationId) => {
    Alert.alert(
      'Reject Application',
      'Are you sure you want to reject this application?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Reject',
          style: 'destructive',
          onPress: async () => {
            try {
              await axios.post(
                `${API_BASE_URL}/api/gig-applications/${applicationId}/reject/`,
                {},
                { headers: { Authorization: `Token ${token}` } }
              );
              Alert.alert('Success', 'Application rejected');
              fetchApplications();
            } catch (error) {
              Alert.alert('Error', 'Failed to reject application');
            }
          },
        },
      ]
    );
  };

  const handleCompleteGig = async () => {
    Alert.alert(
      'Complete Gig',
      'Mark this gig as completed?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Complete',
          onPress: async () => {
            try {
              await axios.post(
                `${API_BASE_URL}/api/gigs/${gigId}/complete/`,
                {},
                { headers: { Authorization: `Token ${token}` } }
              );
              Alert.alert('Success', 'Gig marked as completed');
              fetchGig();
            } catch (error) {
              Alert.alert('Error', 'Failed to complete gig');
            }
          },
        },
      ]
    );
  };

  const handlePolicyAccept = () => {
    setShowPolicyModal(false);
    if (pendingAction === 'apply') {
      navigation.navigate('ApplyGig', { gigId });
    } else if (typeof pendingAction === 'function') {
      pendingAction();
    }
    setPendingAction(null);
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={BRAND_DARK_GREEN} />
      </View>
    );
  }

  if (!gig) return null;

  const isOwner = user && gig.client?.id === user.id;
  const currencySymbol = gig.currency?.currencyName === 'NGN' ? '₦' : gig.currency?.currencyName || '';
  const canApply = !isOwner && gig.status === 'open';
  const getClientProfilePic = () => {
    if (!gig.client?.profile_pics) return null;
    const pic = gig.client.profile_pics;
    if (typeof pic === 'string') {
      return pic.startsWith('http') ? pic : `${API_BASE_URL.replace('/api', '')}${pic}`;
    }
    return pic;
  };
  
  const clientProfilePic = getClientProfilePic();

  return (
    <View style={styles.container}>
      <ScrollView style={styles.scrollView} contentContainerStyle={styles.contentContainer}>
        {/* Header */}
        <View style={styles.header}>
          <TouchableOpacity onPress={() => navigation.goBack()}>
            <Ionicons name="arrow-back" size={24} color={BRAND_YELLOW} />
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Gig Details</Text>
          <View style={{ width: 24 }} />
        </View>

        {/* Gig Info */}
        <View style={styles.gigCard}>
          <View style={styles.gigHeader}>
            <Text style={styles.title}>{gig.title}</Text>
            <View style={[styles.statusBadge, { backgroundColor: getStatusColor(gig.status) }]}>
              <Text style={styles.statusText}>{gig.status_display}</Text>
            </View>
          </View>

          {/* Client Info */}
          <View style={styles.clientInfo}>
            {clientProfilePic ? (
              <Image source={{ uri: clientProfilePic }} style={styles.avatar} />
            ) : (
              <View style={styles.avatarPlaceholder}>
                <Ionicons name="person" size={20} color="#999" />
              </View>
            )}
            <View style={styles.clientDetails}>
              <Text style={styles.clientName}>
                {gig.client?.first_name} {gig.client?.last_name}
              </Text>
              <Text style={styles.clientUsername}>@{gig.client?.username}</Text>
            </View>
          </View>

          {/* Description */}
          <Text style={styles.sectionTitle}>Description</Text>
          <Text style={styles.description}>{gig.description}</Text>

          {/* Details Grid */}
          <View style={styles.detailsGrid}>
            <View style={styles.detailItem}>
              <Ionicons name="cash-outline" size={20} color={BRAND_BROWN} />
              <View style={styles.detailContent}>
                <Text style={styles.detailLabel}>Budget</Text>
                <Text style={styles.detailValue}>
                  {currencySymbol}{parseFloat(gig.budget).toLocaleString()}
                </Text>
              </View>
            </View>
            <View style={styles.detailItem}>
              <Ionicons name="calendar-outline" size={20} color={BRAND_BROWN} />
              <View style={styles.detailContent}>
                <Text style={styles.detailLabel}>Deadline</Text>
                <Text style={styles.detailValue}>
                  {new Date(gig.deadline).toLocaleDateString()}
                </Text>
              </View>
            </View>
            {gig.category && (
              <View style={styles.detailItem}>
                <Ionicons name="pricetag-outline" size={20} color={BRAND_BROWN} />
                <View style={styles.detailContent}>
                  <Text style={styles.detailLabel}>Category</Text>
                  <Text style={styles.detailValue}>{gig.category.name}</Text>
                </View>
              </View>
            )}
          </View>

          {/* Required Skills */}
          {gig.required_skills && (
            <>
              <Text style={styles.sectionTitle}>Required Skills</Text>
              <Text style={styles.skillsText}>{gig.required_skills}</Text>
            </>
          )}

          {/* Policy Warning */}
          {gig.policy_warning && (
            <View style={styles.warningBox}>
              <Ionicons name="warning" size={20} color="#FF6B6B" />
              <Text style={styles.warningText}>{gig.policy_warning}</Text>
            </View>
          )}

          {/* Escrow Status */}
          {gig.escrow_status !== 'pending' && (
            <View style={styles.escrowBox}>
              <Ionicons name="lock-closed" size={20} color={BRAND_DARK_GREEN} />
              <Text style={styles.escrowText}>
                Escrow: {gig.escrow_status.charAt(0).toUpperCase() + gig.escrow_status.slice(1)}
              </Text>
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
                    <Text style={styles.applicationFreelancer}>
                      {app.freelancer?.first_name} {app.freelancer?.last_name}
                    </Text>
                    <View style={[styles.appStatusBadge, { backgroundColor: getAppStatusColor(app.status) }]}>
                      <Text style={styles.appStatusText}>{app.status_display}</Text>
                    </View>
                  </View>
                  <Text style={styles.applicationMessage} numberOfLines={3}>
                    {app.proposal_message}
                  </Text>
                  <View style={styles.applicationMeta}>
                    <Text style={styles.applicationPrice}>
                      {currencySymbol}{parseFloat(app.proposed_price).toLocaleString()}
                    </Text>
                    <Text style={styles.applicationTime}>{app.estimated_delivery_time}</Text>
                  </View>
                  {app.status === 'pending' && (
                    <View style={styles.applicationActions}>
                      <TouchableOpacity
                        style={[styles.actionButton, styles.acceptButton]}
                        onPress={() => handleAcceptApplication(app.id)}
                      >
                        <Text style={styles.acceptButtonText}>Accept</Text>
                      </TouchableOpacity>
                      <TouchableOpacity
                        style={[styles.actionButton, styles.rejectButton]}
                        onPress={() => handleRejectApplication(app.id)}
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
            <Text style={styles.applyButtonText}>Apply for this Gig</Text>
          </TouchableOpacity>
        )}
        {isOwner && gig.status === 'in_progress' && (
          <TouchableOpacity
            style={styles.completeButton}
            onPress={handleCompleteGig}
          >
            <Ionicons name="checkmark-circle" size={20} color={BRAND_YELLOW} />
            <Text style={styles.completeButtonText}>Mark as Completed</Text>
          </TouchableOpacity>
        )}
      </View>

      {/* Policy Modal */}
      <PolicyWarningModal
        visible={showPolicyModal}
        onAccept={handlePolicyAccept}
        onCancel={() => {
          setShowPolicyModal(false);
          setPendingAction(null);
        }}
      />
    </View>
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
  gigCard: {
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
  gigHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 16,
  },
  title: {
    flex: 1,
    fontSize: 24,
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
    fontSize: 12,
    fontWeight: '600',
  },
  clientInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 20,
    paddingBottom: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#f0f0f0',
  },
  avatar: {
    width: 50,
    height: 50,
    borderRadius: 25,
    marginRight: 12,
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
  clientDetails: {
    flex: 1,
  },
  clientName: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_DARK_GREEN,
  },
  clientUsername: {
    fontSize: 14,
    color: '#666',
    marginTop: 2,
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
  detailsGrid: {
    marginVertical: 16,
  },
  detailItem: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 12,
  },
  detailContent: {
    marginLeft: 12,
    flex: 1,
  },
  detailLabel: {
    fontSize: 12,
    color: '#666',
    marginBottom: 2,
  },
  detailValue: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_BROWN,
  },
  skillsText: {
    fontSize: 15,
    color: '#333',
    lineHeight: 22,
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
  escrowBox: {
    flexDirection: 'row',
    backgroundColor: '#E8F5E9',
    padding: 12,
    borderRadius: 8,
    marginVertical: 16,
    alignItems: 'center',
  },
  escrowText: {
    marginLeft: 8,
    fontSize: 14,
    color: BRAND_DARK_GREEN,
    fontWeight: '600',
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
    marginBottom: 8,
  },
  applicationFreelancer: {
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
  applicationMessage: {
    fontSize: 14,
    color: '#666',
    marginBottom: 8,
    lineHeight: 20,
  },
  applicationMeta: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  applicationPrice: {
    fontSize: 16,
    fontWeight: 'bold',
    color: BRAND_BROWN,
  },
  applicationTime: {
    fontSize: 14,
    color: '#666',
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
  acceptButton: {
    backgroundColor: BRAND_DARK_GREEN,
  },
  acceptButtonText: {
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
  completeButton: {
    backgroundColor: '#4CAF50',
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 16,
    borderRadius: 8,
    gap: 8,
  },
  completeButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
});

export default GigDetailScreen;

