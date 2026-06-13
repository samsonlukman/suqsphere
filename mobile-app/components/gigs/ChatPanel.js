import React, { useEffect, useState, useRef } from 'react';
import { View, Text, TextInput, TouchableOpacity, FlatList, StyleSheet, ActivityIndicator } from 'react-native';
import { BRAND_BROWN, BRAND_DARK_GREEN, BRAND_WHITE, BRAND_YELLOW } from '../../theme/brand';

/**
 * Job-scoped chat placeholder — loads conversation id via gigs API.
 * Full message send/receive uses main app messaging when conversation_id is wired.
 */
export default function ChatPanel({ gigsApi, gigId, freelancerId, currentUserId, pollInterval = 8000 }) {
  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(true);
  const timer = useRef(null);

  const loadConversation = async () => {
    try {
      const res = await gigsApi.getGigConversation(gigId, freelancerId);
      setConversation(res.data);
    } catch (e) {
      console.warn('Chat conversation', e?.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadConversation();
    timer.current = setInterval(loadConversation, pollInterval);
    return () => clearInterval(timer.current);
  }, [gigId, freelancerId]);

  const send = () => {
    if (!text.trim()) return;
    setMessages((prev) => [
      ...prev,
      { id: String(Date.now()), content: text.trim(), senderId: currentUserId, createdAt: new Date().toISOString() },
    ]);
    setText('');
  };

  if (loading) {
    return <ActivityIndicator style={{ marginVertical: 16 }} color={BRAND_BROWN} />;
  }

  return (
    <View style={styles.wrap}>
      <Text style={styles.title}>Messages</Text>
      {conversation ? (
        <Text style={styles.hint}>Chat with {conversation.other_user?.username}</Text>
      ) : (
        <Text style={styles.hint}>Conversation will open in SuqSphere Messages.</Text>
      )}
      <FlatList
        data={messages}
        keyExtractor={(item) => item.id}
        style={styles.list}
        ListEmptyComponent={<Text style={styles.empty}>No messages yet. Coordinate job details here.</Text>}
        renderItem={({ item }) => (
          <View style={[styles.bubble, item.senderId === currentUserId ? styles.mine : styles.theirs]}>
            <Text style={styles.bubbleText}>{item.content}</Text>
          </View>
        )}
      />
      <View style={styles.inputRow}>
        <TextInput style={styles.input} value={text} onChangeText={setText} placeholder="Type a message..." />
        <TouchableOpacity style={styles.sendBtn} onPress={send}>
          <Text style={styles.sendText}>Send</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { marginTop: 12, borderTopWidth: 1, borderTopColor: '#eee', paddingTop: 12 },
  title: { fontSize: 16, fontWeight: '700', color: BRAND_DARK_GREEN },
  hint: { fontSize: 12, color: '#888', marginBottom: 8 },
  list: { maxHeight: 200 },
  empty: { color: '#999', fontStyle: 'italic', paddingVertical: 12 },
  bubble: { padding: 10, borderRadius: 10, marginBottom: 6, maxWidth: '85%' },
  mine: { alignSelf: 'flex-end', backgroundColor: BRAND_YELLOW },
  theirs: { alignSelf: 'flex-start', backgroundColor: '#eee' },
  bubbleText: { color: BRAND_DARK_GREEN },
  inputRow: { flexDirection: 'row', marginTop: 8 },
  input: { flex: 1, borderWidth: 1, borderColor: '#ddd', borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8 },
  sendBtn: { marginLeft: 8, backgroundColor: BRAND_BROWN, borderRadius: 8, paddingHorizontal: 14, justifyContent: 'center' },
  sendText: { color: BRAND_WHITE, fontWeight: '700' },
});
