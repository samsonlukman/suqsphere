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
import { Picker } from '@react-native-picker/picker';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';
import { useAuth } from '../contexts/AuthContext';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const JOB_TYPES = [
  { value: 'full_time', label: 'Full Time' },
  { value: 'part_time', label: 'Part Time' },
  { value: 'contract', label: 'Contract' },
  { value: 'internship', label: 'Internship' },
  { value: 'remote', label: 'Remote' },
];

const SALARY_TYPES = [
  { value: 'hourly', label: 'Per Hour' },
  { value: 'daily', label: 'Per Day' },
  { value: 'weekly', label: 'Per Week' },
  { value: 'monthly', label: 'Per Month' },
  { value: 'yearly', label: 'Per Year' },
];

const CreateJobScreen = ({ navigation }) => {
  const { token } = useAuth();
  const [loading, setLoading] = useState(false);
  const [categories, setCategories] = useState([]);
  const [currencies, setCurrencies] = useState([]);

  // Form fields
  const [jobTitle, setJobTitle] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [jobType, setJobType] = useState('full_time');
  const [location, setLocation] = useState('');
  const [categoryId, setCategoryId] = useState(null);
  const [description, setDescription] = useState('');
  const [requirements, setRequirements] = useState('');
  const [salaryMin, setSalaryMin] = useState('');
  const [salaryMax, setSalaryMax] = useState('');
  const [salaryCurrencyId, setSalaryCurrencyId] = useState(null);
  const [salaryType, setSalaryType] = useState('monthly');

  useEffect(() => {
    fetchCategories();
    fetchCurrencies();
  }, []);

  const fetchCategories = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/job-categories/`);
      setCategories(response.data);
    } catch (error) {
      console.error('Error fetching categories:', error);
    }
  };

  const fetchCurrencies = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/currencies/`);
      setCurrencies(response.data);
      const ngn = response.data.find((c) => c.currencyName === 'NGN');
      if (ngn) setSalaryCurrencyId(ngn.id);
    } catch (error) {
      console.error('Error fetching currencies:', error);
    }
  };

  const handleSubmit = async () => {
    // Validation
    if (!jobTitle.trim()) {
      Alert.alert('Error', 'Please enter a job title');
      return;
    }
    if (!companyName.trim()) {
      Alert.alert('Error', 'Please enter company name');
      return;
    }
    if (!location.trim()) {
      Alert.alert('Error', 'Please enter location');
      return;
    }
    if (!description.trim()) {
      Alert.alert('Error', 'Please enter job description');
      return;
    }
    if (!requirements.trim()) {
      Alert.alert('Error', 'Please enter job requirements');
      return;
    }

    try {
      setLoading(true);
      const payload = {
        job_title: jobTitle.trim(),
        company_name: companyName.trim(),
        job_type: jobType,
        location: location.trim(),
        category: categoryId,
        description: description.trim(),
        requirements: requirements.trim(),
        salary_type: salaryType,
      };

      if (salaryMin) payload.salary_min = parseFloat(salaryMin);
      if (salaryMax) payload.salary_max = parseFloat(salaryMax);
      if (salaryCurrencyId) payload.salary_currency = salaryCurrencyId;

      const response = await axios.post(
        `${API_BASE_URL}/api/jobs/create/`,
        payload,
        {
          headers: {
            Authorization: `Token ${token}`,
          },
        }
      );

      Alert.alert('Success', 'Job listing created successfully!', [
        { text: 'OK', onPress: () => navigation.goBack() },
      ]);
    } catch (error) {
      console.error('Error creating job:', error);
      Alert.alert('Error', error.response?.data?.error || 'Failed to create job listing');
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
        <Text style={styles.headerTitle}>Create Job Listing</Text>
        <View style={{ width: 24 }} />
      </View>

      <View style={styles.form}>
        <Text style={styles.label}>Job Title *</Text>
        <TextInput
          style={styles.input}
          placeholder="e.g., Senior Software Engineer"
          value={jobTitle}
          onChangeText={setJobTitle}
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>Company Name *</Text>
        <TextInput
          style={styles.input}
          placeholder="Your company name"
          value={companyName}
          onChangeText={setCompanyName}
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>Job Type *</Text>
        <View style={styles.pickerContainer}>
          <Picker
            selectedValue={jobType}
            onValueChange={(itemValue) => setJobType(itemValue)}
            style={styles.picker}
          >
            {JOB_TYPES.map((type) => (
              <Picker.Item key={type.value} label={type.label} value={type.value} />
            ))}
          </Picker>
        </View>

        <Text style={styles.label}>Location *</Text>
        <TextInput
          style={styles.input}
          placeholder="e.g., Lagos, Nigeria or Remote"
          value={location}
          onChangeText={setLocation}
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>Category</Text>
        <View style={styles.pickerContainer}>
          <Picker
            selectedValue={categoryId}
            onValueChange={(itemValue) => setCategoryId(itemValue)}
            style={styles.picker}
          >
            <Picker.Item label="Select a category" value={null} />
            {categories.map((cat) => (
              <Picker.Item key={cat.id} label={cat.name} value={cat.id} />
            ))}
          </Picker>
        </View>

        <Text style={styles.label}>Job Description *</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Describe the role and responsibilities..."
          value={description}
          onChangeText={setDescription}
          multiline
          numberOfLines={6}
          textAlignVertical="top"
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>Requirements *</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder="Required skills, experience, education..."
          value={requirements}
          onChangeText={setRequirements}
          multiline
          numberOfLines={6}
          textAlignVertical="top"
          placeholderTextColor="#999"
        />

        <Text style={styles.label}>Salary Range (Optional)</Text>
        <View style={styles.salaryRow}>
          <View style={styles.salaryInput}>
            <Text style={styles.sublabel}>Minimum</Text>
            <TextInput
              style={styles.input}
              placeholder="0"
              value={salaryMin}
              onChangeText={setSalaryMin}
              keyboardType="decimal-pad"
              placeholderTextColor="#999"
            />
          </View>
          <View style={styles.salaryInput}>
            <Text style={styles.sublabel}>Maximum</Text>
            <TextInput
              style={styles.input}
              placeholder="0"
              value={salaryMax}
              onChangeText={setSalaryMax}
              keyboardType="decimal-pad"
              placeholderTextColor="#999"
            />
          </View>
        </View>

        <View style={styles.salaryRow}>
          <View style={styles.salaryInput}>
            <Text style={styles.sublabel}>Currency</Text>
            <View style={styles.pickerContainer}>
              <Picker
                selectedValue={salaryCurrencyId}
                onValueChange={(itemValue) => setSalaryCurrencyId(itemValue)}
                style={styles.picker}
              >
                {currencies.map((curr) => (
                  <Picker.Item key={curr.id} label={curr.currencyName} value={curr.id} />
                ))}
              </Picker>
            </View>
          </View>
          <View style={styles.salaryInput}>
            <Text style={styles.sublabel}>Per</Text>
            <View style={styles.pickerContainer}>
              <Picker
                selectedValue={salaryType}
                onValueChange={(itemValue) => setSalaryType(itemValue)}
                style={styles.picker}
              >
                {SALARY_TYPES.map((type) => (
                  <Picker.Item key={type.value} label={type.label} value={type.value} />
                ))}
              </Picker>
            </View>
          </View>
        </View>

        <TouchableOpacity
          style={[styles.submitButton, loading && styles.submitButtonDisabled]}
          onPress={handleSubmit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color={BRAND_YELLOW} />
          ) : (
            <>
              <Text style={styles.submitButtonText}>Post Job</Text>
              <Ionicons name="checkmark-circle" size={20} color={BRAND_YELLOW} />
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
  sublabel: {
    fontSize: 14,
    fontWeight: '500',
    color: BRAND_DARK_GREEN,
    marginBottom: 6,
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
  salaryRow: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 12,
  },
  salaryInput: {
    flex: 1,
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

export default CreateJobScreen;

