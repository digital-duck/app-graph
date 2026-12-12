import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { DueDateField } from '../../components/DueDateField';
import { ApiError } from '../../http';
import { PRIORITIES, PRIORITY_NAMES, STATUSES, STATUS_NAMES } from '../../labels';
import { getPersonalTask, updateTask } from '../../tasksApi';
import type { Task, TaskChanges, TaskStatus } from '../../tasksApi';

export default function EditTask() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(true);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [status, setStatus] = useState<TaskStatus>('backlog');
  const [priority, setPriority] = useState(2);
  const [dueDate, setDueDate] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    getPersonalTask(Number(id))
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
      .catch((e: unknown) => {
        if (!active) return;
        setError(e instanceof Error ? e.message : String(e));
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
      setError('A title is needed.');
      return;
    }
    const changes: TaskChanges = {};
    if (trimmedTitle !== task.title) changes.title = trimmedTitle;
    if (description.trim() !== task.description) changes.description = description.trim();
    if (status !== task.status) changes.status = status;
    if (priority !== task.priority) changes.priority = priority;
    if (dueDate !== task.due_date) changes.due_date = dueDate;
    if (Object.keys(changes).length === 0) {
      setError(null);
      router.back();
      return;
    }
    setError(null);
    setSaving(true);
    try {
      await updateTask(task.id, changes);
      router.back();
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) {
        router.back();
        return;
      }
      if (e instanceof ApiError && e.status !== undefined) {
        setError(e.detail);
      } else {
        setError(e instanceof Error ? e.message : String(e));
      }
      setSaving(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text accessibilityRole="header" style={styles.heading}>
        Edit task
      </Text>
      {loading ? null : (
        <>
          {task !== null && (
            <>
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
              <View style={styles.group}>
                {STATUSES.map((value) => (
                  <Pressable
                    key={value}
                    accessibilityRole="radio"
                    accessibilityLabel={STATUS_NAMES[value]}
                    accessibilityState={{ selected: status === value }}
                    onPress={() => setStatus(value)}
                    style={[styles.choice, status === value && styles.choiceSelected]}
                  >
                    <Text>{STATUS_NAMES[value]}</Text>
                  </Pressable>
                ))}
              </View>
              <View style={styles.group}>
                {PRIORITIES.map((value) => (
                  <Pressable
                    key={value}
                    accessibilityRole="radio"
                    accessibilityLabel={PRIORITY_NAMES[value]}
                    accessibilityState={{ selected: priority === value }}
                    onPress={() => setPriority(value)}
                    style={[styles.choice, priority === value && styles.choiceSelected]}
                  >
                    <Text>{PRIORITY_NAMES[value]}</Text>
                  </Pressable>
                ))}
              </View>
              <DueDateField value={dueDate} onChange={setDueDate} />
            </>
          )}
          {error !== null && <Text style={styles.error}>{error}</Text>}
          {task !== null && (
            <View style={styles.group}>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Save"
                onPress={save}
                style={[styles.button, styles.primary]}
              >
                <Text style={styles.primaryText}>Save</Text>
              </Pressable>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Cancel"
                onPress={() => router.back()}
                style={styles.button}
              >
                <Text>Cancel</Text>
              </Pressable>
            </View>
          )}
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 16,
    gap: 16,
  },
  heading: {
    fontSize: 24,
    fontWeight: '700',
  },
  input: {
    borderWidth: 1,
    borderColor: '#d1d5db',
    borderRadius: 6,
    padding: 10,
    fontSize: 16,
  },
  multiline: {
    minHeight: 100,
    textAlignVertical: 'top',
  },
  group: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  choice: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  choiceSelected: {
    backgroundColor: '#93c5fd',
  },
  button: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  primary: {
    backgroundColor: '#2563eb',
  },
  primaryText: {
    color: '#ffffff',
  },
  error: {
    color: '#b91c1c',
  },
});