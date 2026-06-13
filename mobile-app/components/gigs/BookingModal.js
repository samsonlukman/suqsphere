import React, { useState } from 'react';
import {
  Modal,
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  ActivityIndicator,
  Alert,
  Platform,
} from 'react-native';
import DateTimePicker from '@react-native-community/datetimepicker';
import { Picker } from '@react-native-picker/picker';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_WHITE, BRAND_YELLOW } from '../../theme/brand';
import { NIGERIAN_STATES, LAGOS_AREAS } from '../../constants/hireConstants';
import PolicyWarningModal from '../PolicyWarningModal';

const TIME_SLOTS = ['08:00', '09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00', '18:00'];

export default function BookingModal({ visible, onClose, expert, onSubmit, loading }) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [budget, setBudget] = useState('');
  const [state, setState] = useState(expert?.state || 'Lagos');
  const [area, setArea] = useState('');
  const [address, setAddress] = useState('');
  const [date, setDate] = useState(new Date());
  const [time, setTime] = useState('10:00');
  const [showDate, setShowDate] = useState(false);
  const [policyVisible, setPolicyVisible] = useState(false);

  const skillId = expert?.primary_skill?.id || expert?.skills?.[0]?.id;

  const handleBook = () => {
    if (!title.trim() || !description.trim() || !budget) {
      Alert.alert('Missing fields', 'Please fill in title, description, and budget.');
      return;
    }
    setPolicyVisible(true);
  };

  const confirmBook = async () => {
    setPolicyVisible(false);
    const scheduledDate = date.toISOString().split('T')[0];
    await onSubmit({
      expert_user_id: expert.user_id,
      skill_id: skillId,
      title: title.trim(),
      description: description.trim(),
      budget: parseFloat(budget),
      scheduled_date: scheduledDate,
      scheduled_time: `${time}:00`,
      state,
      city: state,
      area,
      address,
      policy_accepted: true,
    });
  };

  return (
    <>
      <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
        <View style={styles.overlay}>
          <View style={styles.sheet}>
            <ScrollView>
              <Text style={styles.heading}>Book {expert?.name}</Text>
              <Text style={styles.sub}>{expert?.primary_skill?.name || 'Service'}</Text>

              <Text style={styles.label}>Job title *</Text>
              <TextInput style={styles.input} value={title} onChangeText={setTitle} placeholder="e.g. Fix kitchen sink" />

              <Text style={styles.label}>Description *</Text>
              <TextInput style={[styles.input, styles.textArea]} value={description} onChangeText={setDescription} multiline numberOfLines={4} placeholder="Describe the work needed" />

              <Text style={styles.label}>Budget (₦) *</Text>
              <TextInput style={styles.input} value={budget} onChangeText={setBudget} keyboardType="numeric" placeholder="15000" />

              <Text style={styles.label}>State</Text>
              <View style={styles.pickerWrap}>
                <Picker selectedValue={state} onValueChange={setState}>
                  {NIGERIAN_STATES.map((s) => <Picker.Item key={s} label={s} value={s} />)}
                </Picker>
              </View>

              {state === 'Lagos' && (
                <>
                  <Text style={styles.label}>Area</Text>
                  <View style={styles.pickerWrap}>
                    <Picker selectedValue={area} onValueChange={setArea}>
                      <Picker.Item label="Select area" value="" />
                      {LAGOS_AREAS.map((a) => <Picker.Item key={a} label={a} value={a} />)}
                    </Picker>
                  </View>
                </>
              )}

              <Text style={styles.label}>Address</Text>
              <TextInput style={styles.input} value={address} onChangeText={setAddress} placeholder="Street address" />

              <Text style={styles.label}>Preferred date</Text>
              <TouchableOpacity style={styles.input} onPress={() => setShowDate(true)}>
                <Text>{date.toDateString()}</Text>
              </TouchableOpacity>
              {showDate && (
                <DateTimePicker
                  value={date}
                  mode="date"
                  display={Platform.OS === 'ios' ? 'spinner' : 'default'}
                  minimumDate={new Date()}
                  onChange={(_, selected) => {
                    setShowDate(Platform.OS === 'ios');
                    if (selected) setDate(selected);
                  }}
                />
              )}

              <Text style={styles.label}>Preferred time</Text>
              <View style={styles.pickerWrap}>
                <Picker selectedValue={time} onValueChange={setTime}>
                  {TIME_SLOTS.map((t) => <Picker.Item key={t} label={t} value={t} />)}
                </Picker>
              </View>

              <View style={styles.actions}>
                <TouchableOpacity style={styles.cancelBtn} onPress={onClose}>
                  <Text style={styles.cancelText}>Cancel</Text>
                </TouchableOpacity>
                <TouchableOpacity style={styles.bookBtn} onPress={handleBook} disabled={loading}>
                  {loading ? <ActivityIndicator color={BRAND_DARK_GREEN} /> : <Text style={styles.bookText}>Book Expert</Text>}
                </TouchableOpacity>
              </View>
            </ScrollView>
          </View>
        </View>
      </Modal>
      <PolicyWarningModal
        visible={policyVisible}
        onAccept={confirmBook}
        onCancel={() => setPolicyVisible(false)}
        policyType="gig_application"
      />
    </>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'flex-end' },
  sheet: { backgroundColor: BRAND_WHITE, borderTopLeftRadius: 16, borderTopRightRadius: 16, maxHeight: '90%', padding: 20 },
  heading: { fontSize: 20, fontWeight: '800', color: BRAND_DARK_GREEN },
  sub: { color: BRAND_BROWN, marginBottom: 16, fontWeight: '600' },
  label: { fontSize: 13, fontWeight: '600', color: BRAND_DARK_GREEN, marginTop: 10, marginBottom: 4 },
  input: { borderWidth: 1, borderColor: '#ddd', borderRadius: 8, padding: 12, backgroundColor: '#fafafa' },
  textArea: { minHeight: 90, textAlignVertical: 'top' },
  pickerWrap: { borderWidth: 1, borderColor: '#ddd', borderRadius: 8, overflow: 'hidden' },
  actions: { flexDirection: 'row', gap: 12, marginTop: 20, marginBottom: 24 },
  cancelBtn: { flex: 1, padding: 14, alignItems: 'center', borderRadius: 8, borderWidth: 1, borderColor: '#ccc' },
  cancelText: { color: '#666' },
  bookBtn: { flex: 1, padding: 14, alignItems: 'center', borderRadius: 8, backgroundColor: BRAND_YELLOW },
  bookText: { fontWeight: '800', color: BRAND_DARK_GREEN },
});
