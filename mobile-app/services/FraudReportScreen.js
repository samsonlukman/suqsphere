import React, { useState } from 'react';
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
import { Picker } from '@react-native-picker/picker';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const REPORT_TYPES = [
  { value: 'off_platform_payment', label: 'Off-Platform Payment Request' },
  { value: 'off_platform_communication', label: 'Off-Platform Communication Request' },
  { value: 'suspicious_behavior', label: 'Suspicious Behavior' },
  { value: 'scam', label: 'Scam/Fraud' },
  { value: 'other', label: 'Other' },
];

const FraudReportScreen = ({ route, navigation }) => {
  const { reportedUserId, relatedGigId, relatedJobId } = route.params || {};
  const { token } = useAuth();
  const [loading, setLoading] = useState(false);

  const [reportType, setReportType] = useState('off_platform_payment');
  const [description, setDescription] = useState('');
  const [evidence, setEvidence] = useState('');

  const handleSubmit = async () => {
    if (!description.trim()) {
      Alert.alert('Error', 'Please provide a description of the incident');
      return;
    }

    try {
      setLoading(true);
      const payload = {
        report_type: reportType,
        description: description.trim(),
        evidence: evidence.trim(),
      };

      if (reportedUserId) payload.reported_user = reportedUserId;
      if (relatedGigId) payload.related_gig = relatedGigId;
      if (relatedJobId) payload.related_job = relatedJobId;

      const response = await axios.post(
        `${API_BASE_URL}/api/fraud-reports/create/`,
        payload,
        {
          headers: { Authorization: `Token ${token}` },
        }
      );

      Alert.alert(
        'Report Submitted',
        'Thank you for reporting this incident. We will investigate and take appropriate action.',
        [{ text: 'OK', onPress: () => navigation.goBack() }]
      );
    } catch (error) {
      console.error('Error submitting report:', error);
      Alert.alert('Error', error.response?.data?.error || 'Failed to submit report');
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()}>
          <Ionicons name="arrow-back" size={24} color={BRAND_YELLOW} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Report Fraud</Text>
        <View style={{ width: 24 }} />
      </View>

      <View style={styles.warningBox}>
        <Ionicons name="warning" size={24} color="#FF6B6B" />
        <Text style={styles.warningText}>
          Use this form to report attempts to move communication or payments outside of Suqsphere.
        </Text>
      </View>

      <View style={styles.form}>
        <Text style={styles.label}>Report Type *</Text>
        <View style={styles.pickerContainer}>
          <Picker
            selectedValue={reportType}
            onValueChange={(itemValue) => setReportType(itemValue)}
            style={styles.picker}
          >
            {REPORT_TYPES.map((type) => (
              <Picker.Item key={type.value} label={type.label} value={type.value} />
            ))}
          </Picker>
        </View>

        <Text style={styles.label}>Description *</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Describe what happened. Include details about who attempted to move communication/payment outside the platform..."
          value={description}
          onChangeText={setDescription}
          multiline
          numberOfLines={8}
          textAlignVertical="top"
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>Evidence (Optional)</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Provide screenshots, messages, or other evidence (describe what you have)"
          value={evidence}
          onChangeText={setEvidence}
          multiline
          numberOfLines={4}
          textAlignVertical="top"
          placeholderTextColor="#999"
        />

        <TouchableOpacity
          style={[styles.submitButton, loading && styles.submitButtonDisabled]}
          onPress={handleSubmit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color={BRAND_YELLOW} />
          ) : (
            <>
              <Ionicons name="shield" size={20} color={BRAND_YELLOW} />
              <Text style={styles.submitButtonText}>Submit Report</Text>
            </>
          )}
        </TouchableOpacity>
      </View>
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
  warningBox: {
    flexDirection: 'row',
    backgroundColor: '#FFF3CD',
    margin: 16,
    padding: 16,
    borderRadius: 8,
    borderLeftWidth: 4,
    borderLeftColor: '#FF6B6B',
  },
  warningText: {
    flex: 1,
    marginLeft: 12,
    fontSize: 14,
    color: '#856404',
    lineHeight: 20,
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
  pickerContainer: {
    backgroundColor: '#fff',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ddd',
    overflow: 'hidden',
  },
  picker: {
    height: 50,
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
});

export default FraudReportScreen;

