import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as DocumentPicker from 'expo-document-picker';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';
import useCsrfToken from '../hooks/useCsrfToken';
import PolicyWarningModal from '../components/PolicyWarningModal';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const ApplyGigScreen = ({ route, navigation }) => {
  const { gigId } = route.params;
  const { token } = useAuth();
  const { csrfToken } = useCsrfToken();
  const [loading, setLoading] = useState(false);
  const [gig, setGig] = useState(null);
  const [showPolicyModal, setShowPolicyModal] = useState(false); // Don't show immediately
  const [policyAcceptedOnce, setPolicyAcceptedOnce] = useState(false); // Track if user has accepted once

  // Form fields
  const [proposalMessage, setProposalMessage] = useState('');
  const [proposedPrice, setProposedPrice] = useState('');
  const [estimatedDeliveryTime, setEstimatedDeliveryTime] = useState('');
  const [policyAccepted, setPolicyAccepted] = useState(false);
  const [cvFile, setCvFile] = useState(null); // CV/Resume file

  useEffect(() => {
    fetchGig();
  }, []);

  const fetchGig = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/gigs/${gigId}/`);
      setGig(response.data);
      // Pre-fill proposed price with gig budget
      setProposedPrice(response.data.budget?.toString() || '');
    } catch (error) {
      console.error('Error fetching gig:', error);
      Alert.alert('Error', 'Failed to load gig details');
      navigation.goBack();
    }
  };

  const pickCV = async () => {
    try {
      const result = await DocumentPicker.getDocumentAsync({
        type: ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
        copyToCacheDirectory: true,
      });

      if (!result.canceled && result.assets && result.assets.length > 0) {
        const file = result.assets[0];
        // Validate file size (max 10MB)
        const maxSize = 10 * 1024 * 1024; // 10MB in bytes
        if (file.size && file.size > maxSize) {
          Alert.alert('Error', 'File size must be less than 10MB');
          return;
        }
        setCvFile(file);
      }
    } catch (error) {
      console.error('Error picking CV:', error);
      Alert.alert('Error', 'Failed to pick CV file');
    }
  };

  const handleSubmit = async () => {
    // Validation
    if (!proposalMessage.trim()) {
      Alert.alert('Error', 'Please enter a proposal message');
      return;
    }
    if (!proposedPrice || parseFloat(proposedPrice) <= 0) {
      Alert.alert('Error', 'Please enter a valid proposed price');
      return;
    }
    if (!estimatedDeliveryTime.trim()) {
      Alert.alert('Error', 'Please enter estimated delivery time');
      return;
    }
    // Show policy modal if not accepted yet
    if (!policyAcceptedOnce && !policyAccepted) {
      setShowPolicyModal(true);
      return;
    }
    if (!policyAccepted) {
      Alert.alert('Required', 'You must accept the platform policy');
      setShowPolicyModal(true);
      return;
    }

    try {
      setLoading(true);
      
      // Use FormData if CV is uploaded, otherwise use JSON
      const formData = new FormData();
      formData.append('gig', gigId);
      formData.append('proposal_message', proposalMessage.trim());
      formData.append('proposed_price', parseFloat(proposedPrice));
      formData.append('estimated_delivery_time', estimatedDeliveryTime.trim());
      formData.append('policy_accepted', 'true');
      
      if (cvFile) {
        formData.append('cv', {
          uri: cvFile.uri,
          type: cvFile.mimeType || 'application/pdf',
          name: cvFile.name || 'cv.pdf',
        });
      }

      const headers = {
        Authorization: `Token ${token}`,
      };

      // Add CSRF token if available
      if (csrfToken) {
        headers['X-CSRFToken'] = csrfToken;
      }

      // Set Content-Type based on whether we have a file
      if (cvFile) {
        headers['Content-Type'] = 'multipart/form-data';
      } else {
        headers['Content-Type'] = 'application/json';
      }

      const response = await axios.post(
        `${API_BASE_URL}/api/gig-applications/create/`,
        cvFile ? formData : {
          gig: gigId,
          proposal_message: proposalMessage.trim(),
          proposed_price: parseFloat(proposedPrice),
          estimated_delivery_time: estimatedDeliveryTime.trim(),
          policy_accepted: true,
        },
        { headers }
      );

      Alert.alert('Success', 'Application submitted successfully!', [
        { text: 'OK', onPress: () => navigation.goBack() },
      ]);
    } catch (error) {
      console.error('Error submitting application:', error);
      Alert.alert('Error', error.response?.data?.error || 'Failed to submit application');
    } finally {
      setLoading(false);
    }
  };

  const handlePolicyAccept = () => {
    setPolicyAccepted(true);
    setPolicyAcceptedOnce(true); // Mark that user has accepted once
    setShowPolicyModal(false); // Close modal and proceed to form
  };

  // Show policy modal when component mounts if user hasn't accepted yet
  useEffect(() => {
    if (!policyAcceptedOnce && gig) {
      setShowPolicyModal(true);
    }
  }, [gig, policyAcceptedOnce]);

  if (!gig) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={BRAND_DARK_GREEN} />
      </View>
    );
  }

  const currencySymbol = gig.currency?.currencyName === 'NGN' ? '₦' : gig.currency?.currencyName || '';

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()}>
          <Ionicons name="arrow-back" size={24} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Apply for Gig</Text>
        <View style={{ width: 24 }} />
      </View>

      <View style={styles.gigInfo}>
        <Text style={styles.gigTitle}>{gig.title}</Text>
        <Text style={styles.gigBudget}>
          Budget: {currencySymbol}{parseFloat(gig.budget).toLocaleString()}
        </Text>
      </View>

      <View style={styles.form}>
        <Text style={styles.label}>Proposal Message *</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Explain why you're the best fit for this gig and how you'll approach the work..."
          value={proposalMessage}
          onChangeText={setProposalMessage}
          multiline
          numberOfLines={8}
          textAlignVertical="top"
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>Proposed Price *</Text>
        <View style={styles.priceContainer}>
          <Text style={styles.currencySymbol}>{currencySymbol}</Text>
          <TextInput
            style={[styles.input, styles.priceInput]}
            placeholder="0.00"
            value={proposedPrice}
            onChangeText={setProposedPrice}
            keyboardType="decimal-pad"
            placeholderTextColor="#999"
          />
        </View>
        <Text style={styles.hint}>Original budget: {currencySymbol}{parseFloat(gig.budget).toLocaleString()}</Text>

        <Text style={styles.label}>Estimated Delivery Time *</Text>
        <TextInput
          style={styles.input}
          placeholder="e.g., 2 weeks, 1 month, 3 days"
          value={estimatedDeliveryTime}
          onChangeText={setEstimatedDeliveryTime}
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>CV/Resume (Optional)</Text>
        <Text style={styles.hint}>Upload your CV in PDF, DOC, or DOCX format (max 10MB)</Text>
        <TouchableOpacity
          style={styles.cvButton}
          onPress={pickCV}
        >
          <Ionicons name="document-attach" size={20} color={BRAND_DARK_GREEN} />
          <Text style={styles.cvButtonText}>
            {cvFile ? cvFile.name : 'Upload CV (PDF/DOC/DOCX)'}
          </Text>
        </TouchableOpacity>
        {cvFile && (
          <TouchableOpacity
            style={styles.removeCvButton}
            onPress={() => setCvFile(null)}
          >
            <Ionicons name="close-circle" size={16} color="#F44336" />
            <Text style={styles.removeCvText}>Remove CV</Text>
          </TouchableOpacity>
        )}

        <TouchableOpacity
          style={[styles.checkboxContainer, policyAccepted && styles.checkboxContainerChecked]}
          onPress={() => setPolicyAccepted(!policyAccepted)}
        >
          <View style={[styles.checkbox, policyAccepted && styles.checkboxChecked]}>
            {policyAccepted && <Ionicons name="checkmark" size={16} color={BRAND_YELLOW} />}
          </View>
          <Text style={styles.checkboxLabel}>
            I have read and accept the platform policy
          </Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.submitButton, loading && styles.submitButtonDisabled]}
          onPress={handleSubmit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color={BRAND_YELLOW} />
          ) : (
            <>
              <Text style={styles.submitButtonText}>Submit Application</Text>
              <Ionicons name="send" size={20} color={BRAND_YELLOW} />
            </>
          )}
        </TouchableOpacity>
      </View>

      <PolicyWarningModal
        visible={showPolicyModal}
        onAccept={handlePolicyAccept}
        onCancel={() => {
          setShowPolicyModal(false);
          navigation.goBack();
        }}
        onClose={() => {
          setShowPolicyModal(false);
          navigation.goBack();
        }}
        policyType="gig_application"
      />
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  contentContainer: {
    paddingBottom: 40,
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
  gigInfo: {
    backgroundColor: '#fff',
    padding: 16,
    margin: 16,
    borderRadius: 12,
    borderLeftWidth: 4,
    borderLeftColor: BRAND_DARK_GREEN,
  },
  gigTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginBottom: 8,
  },
  gigBudget: {
    fontSize: 16,
    color: BRAND_BROWN,
    fontWeight: '600',
  },
  form: {
    padding: 16,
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
    height: 150,
    paddingTop: 12,
  },
  priceContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#fff',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ddd',
    paddingLeft: 12,
  },
  currencySymbol: {
    fontSize: 16,
    fontWeight: '600',
    color: BRAND_BROWN,
    marginRight: 8,
  },
  priceInput: {
    flex: 1,
    borderWidth: 0,
    paddingLeft: 0,
  },
  hint: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
    fontStyle: 'italic',
  },
  checkboxContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 20,
    padding: 12,
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
  },
  checkboxContainerChecked: {
    backgroundColor: '#E8F5E9',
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
    lineHeight: 20,
  },
  submitButton: {
    backgroundColor: BRAND_DARK_GREEN,
    borderRadius: 8,
    padding: 16,
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 24,
    gap: 8,
  },
  submitButtonDisabled: {
    opacity: 0.6,
  },
  submitButtonText: {
    color: BRAND_YELLOW,
    fontSize: 18,
    fontWeight: 'bold',
  },
  cvButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#fff',
    padding: 12,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ddd',
    marginTop: 8,
    gap: 8,
  },
  cvButtonText: {
    fontSize: 14,
    color: BRAND_DARK_GREEN,
    fontWeight: '500',
  },
  removeCvButton: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 8,
    gap: 4,
  },
  removeCvText: {
    fontSize: 12,
    color: '#F44336',
    fontWeight: '500',
  },
});

export default ApplyGigScreen;

