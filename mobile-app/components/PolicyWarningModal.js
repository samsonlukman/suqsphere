import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  Modal,
  TouchableOpacity,
  ScrollView,
  Alert,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';

const BRAND_DARK_GREEN = '#354b32';
const BRAND_YELLOW = '#fee367';
const BRAND_BROWN = '#654321';

const POLICY_WARNING = `⚠️ IMPORTANT WARNING: 

Do not take this job or payment outside of Suqsphere. Suqsphere is not liable for disputes, fraud, or losses that occur outside the platform. 

All communication and payments must remain within the Suqsphere platform for your protection.

By proceeding, you agree to:
• Keep all communication within Suqsphere
• Process all payments through Suqsphere's escrow system
• Report any attempts to move communication or payments outside the platform
• Understand that Suqsphere is not liable for disputes outside the platform`;

const PolicyWarningModal = ({ visible, onAccept, onCancel, onClose, policyType = 'general' }) => {
  const [accepted, setAccepted] = useState(false);

  // Use onClose if provided, otherwise fall back to onCancel
  const handleClose = onClose || onCancel || (() => {});

  const handleAccept = () => {
    if (!accepted) {
      Alert.alert('Required', 'You must check the box to accept the policy');
      return;
    }
    setAccepted(false); // Reset for next use
    // Call onAccept if it's a function
    if (onAccept && typeof onAccept === 'function') {
      onAccept();
    }
  };

  const handleCancel = () => {
    setAccepted(false);
    // Call handleClose (which uses onClose or onCancel) if it's a function
    if (handleClose && typeof handleClose === 'function') {
      handleClose();
    }
  };

  return (
    <Modal
      visible={visible}
      transparent={true}
      animationType="fade"
      onRequestClose={handleCancel || handleClose}
    >
      <View style={styles.overlay}>
        <View style={styles.modalContainer}>
          <View style={styles.header}>
            <Ionicons name="warning" size={32} color="#FF6B6B" />
            <Text style={styles.title}>Platform Policy Warning</Text>
          </View>

          <ScrollView style={styles.content} showsVerticalScrollIndicator={true}>
            <Text style={styles.warningText}>{POLICY_WARNING}</Text>
          </ScrollView>

          <TouchableOpacity
            style={styles.checkboxContainer}
            onPress={() => setAccepted(!accepted)}
          >
            <View style={[styles.checkbox, accepted && styles.checkboxChecked]}>
              {accepted && <Ionicons name="checkmark" size={16} color={BRAND_YELLOW} />}
            </View>
            <Text style={styles.checkboxLabel}>
              I understand and agree to keep all communication and payments within Suqsphere
            </Text>
          </TouchableOpacity>

          <View style={styles.buttonContainer}>
            <TouchableOpacity
              style={[styles.button, styles.cancelButton]}
              onPress={handleCancel}
            >
              <Text style={styles.cancelButtonText}>Cancel</Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.button, styles.acceptButton, !accepted && styles.acceptButtonDisabled]}
              onPress={handleAccept}
              disabled={!accepted}
            >
              <Text style={styles.acceptButtonText}>Accept & Continue</Text>
            </TouchableOpacity>
          </View>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.7)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  modalContainer: {
    backgroundColor: '#fff',
    borderRadius: 16,
    width: '100%',
    maxWidth: 400,
    maxHeight: '80%',
    padding: 20,
  },
  header: {
    alignItems: 'center',
    marginBottom: 20,
  },
  title: {
    fontSize: 20,
    fontWeight: 'bold',
    color: BRAND_DARK_GREEN,
    marginTop: 12,
    textAlign: 'center',
  },
  content: {
    maxHeight: 300,
    marginBottom: 16,
  },
  warningText: {
    fontSize: 15,
    lineHeight: 24,
    color: '#333',
    textAlign: 'left',
  },
  checkboxContainer: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginBottom: 20,
    padding: 12,
    backgroundColor: '#f9f9f9',
    borderRadius: 8,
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
    marginTop: 2,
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
  buttonContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  button: {
    flex: 1,
    padding: 14,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  cancelButton: {
    backgroundColor: '#f0f0f0',
    borderWidth: 1,
    borderColor: '#ddd',
  },
  cancelButtonText: {
    color: '#666',
    fontSize: 16,
    fontWeight: '600',
  },
  acceptButton: {
    backgroundColor: BRAND_DARK_GREEN,
  },
  acceptButtonDisabled: {
    opacity: 0.5,
  },
  acceptButtonText: {
    color: BRAND_YELLOW,
    fontSize: 16,
    fontWeight: 'bold',
  },
});

export default PolicyWarningModal;

