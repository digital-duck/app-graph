// src/app/task/[id].tsx
import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { getPersonalTask, updateTask } from '../../tasksApi';
import type { Task, TaskChanges, TaskStatus } from '../../tasksApi';
import { ApiError } from '../../http';
import { PRIORITIES, PRIORITY_NAMES, STATUSES, STATUS_NAMES } from '../../labels';
import { DueDateField } from '../../components/DueDateField';

function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

export default function EditTask() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = Number(rawId);

  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [status, setStatus] = useState<TaskStatus>('backlog');
  const [priority, setPriority] = useState<number>(2);
  const [dueDate, setDueDate] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    getPersonalTask(id)
      .then((loaded) => {
        if (!active) return;
        if (loaded === null) {
          router.back();
          return;
        }
        setTask(loaded);
        setTitle(loaded.title);
        setDescription(loaded.description);
        setStatus(loaded.status);
        setPriority(loaded.priority);
        setDueDate(loaded.due_date);
        setLoading(false);
      })
      .catch((error: unknown) => {
        if (!active) return;
        setLoadError(describeError(error));
        setLoading(false);
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const save = async () => {
    if (!task || saving) return;
    const trimmedTitle = title.trim();
    if (trimmedTitle.length === 0) {
      setFormError('A title is needed.');
      return;
    }
    setFormError(null);

    const changes: TaskChanges = {};
    if (trimmedTitle !== task.title) changes.title = trimmedTitle;
    const trimmedDescription = description.trim();
    if (trimmedDescription !== task.description) changes.description = trimmedDescription;
    if (status !== task.status) changes.status = status;
    if (priority !== task.priority) changes.priority = priority;
    if (dueDate !== task.due_date) changes.due_date = dueDate;

    if (Object.keys(changes).length === 0) {
      router.back();
      return;
    }

    setSaving(true);
    try {
      await updateTask(task.id, changes);
      router.back();
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        router.back();
        return;
      }
      setFormError(describeError(error));
      setSaving(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text style={styles.heading}>Edit task</Text>
        {loadError !== null && <Text style={styles.error}>{loadError}</Text>}
        {!loading && task !== null && (
          <View style={styles.form}>
            <TextInput
              style={styles.input}
              placeholder="Title"
              accessibilityLabel="Title"
              value={title}
              onChangeText={setTitle}
            />
            <TextInput
              style={[styles.input, styles.multiline]}
              placeholder="Description"
              accessibilityLabel="Description"
              value={description}
              onChangeText={setDescription}
              multiline
            />

            <Text style={styles.sectionLabel}>Status</Text>
            <View style={styles.choices}>
              {STATUSES.map((value) => {
                const selected = value === status;
                return (
                  <Pressable
                    key={value}
                    accessibilityRole="radio"
                    accessibilityLabel={STATUS_NAMES[value]}
                    accessibilityState={{ selected }}
                    onPress={() => setStatus(value)}
                    style={[styles.choice, selected && styles.choiceSelected]}
                  >
                    <Text style={selected ? styles.choiceTextSelected : styles.choiceText}>
                      {STATUS_NAMES[value]}
                    </Text>
                  </Pressable>
                );
              })}
            </View>

            <Text style={styles.sectionLabel}>Priority</Text>
            <View style={styles.choices}>
              {PRIORITIES.map((value) => {
                const selected = value === priority;
                return (
                  <Pressable
                    key={value}
                    accessibilityRole="radio"
                    accessibilityLabel={PRIORITY_NAMES[value]}
                    accessibilityState={{ selected }}
                    onPress={() => setPriority(value)}
                    style={[styles.choice, selected && styles.choiceSelected]}
                  >
                    <Text style={selected ? styles.choiceTextSelected : styles.choiceText}>
                      {PRIORITY_NAMES[value]}
                    </Text>
                  </Pressable>
                );
              })}
            </View>

            <Text style={styles.sectionLabel}>Due date</Text>
            <DueDateField value={dueDate} onChange={setDueDate} />

            {formError !== null && <Text style={styles.error}>{formError}</Text>}

            <View style={styles.actions}>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Cancel"
                onPress={() => router.back()}
                style={[styles.action, styles.cancel]}
              >
                <Text style={styles.cancelText}>Cancel</Text>
              </Pressable>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Save"
                onPress={save}
                style={[styles.action, styles.save]}
              >
                <Text style={styles.saveText}>Save</Text>
              </Pressable>
            </View>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: '#ffffff' },
  content: { padding: 16, gap: 12 },
  heading: { fontSize: 24, fontWeight: '700' },
  form: { gap: 12 },
  input: {
    borderWidth: 1,
    borderColor: '#d1d5db',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 16,
  },
  multiline: { minHeight: 96, textAlignVertical: 'top' },
  sectionLabel: { fontSize: 14, fontWeight: '600', color: '#374151' },
  choices: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  choice: {
    paddingVertical: 8,
    paddingHorizontal: 14,
    borderRadius: 16,
    backgroundColor: '#e5e7eb',
  },
  choiceSelected: { backgroundColor: '#2563eb' },
  choiceText: { fontSize: 14, color: '#111827' },
  choiceTextSelected: { fontSize: 14, color: '#ffffff' },
  error: { color: '#b91c1c', fontSize: 14 },
  actions: { flexDirection: 'row', gap: 12, marginTop: 8 },
  action: {
    flex: 1,
    alignItems: 'center',
    paddingVertical: 12,
    borderRadius: 8,
  },
  cancel: { backgroundColor: '#e5e7eb' },
  save: { backgroundColor: '#2563eb' },
  cancelText: { fontSize: 16, color: '#111827' },
  saveText: { fontSize: 16, color: '#ffffff', fontWeight: '600' },
});