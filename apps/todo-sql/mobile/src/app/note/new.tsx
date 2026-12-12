import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { ApiError } from '../../http';
import { createNote } from '../../notesApi';
import { listProjects } from '../../projectsApi';
import type { Project } from '../../projectsApi';
import { NoteFields } from '../../components/NoteFields';
import type { NoteValue } from '../../components/NoteFields';

const OFFERED_ROLES = ['owner', 'manager', 'member'];

const EMPTY_NOTE: NoteValue = {
  kind: 'note',
  title: '',
  body: '',
  url: '',
  author: '',
  tags: '',
};

export default function NewNote() {
  const router = useRouter();
  const [value, setValue] = useState<NoteValue>(EMPTY_NOTE);
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    listProjects()
      .then((all) => {
        if (active) {
          setProjects(all.filter((project) => OFFERED_ROLES.includes(project.role)));
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const create = async () => {
    const title = value.title.trim();
    if (title.length === 0) {
      setError('A title is needed.');
      return;
    }
    const url = value.url.trim();
    setSaving(true);
    setError(null);
    try {
      await createNote({
        title,
        kind: value.kind,
        body: value.body.trim(),
        url: url.length > 0 ? url : null,
        author: value.author.trim(),
        tags: value.tags
          .split(',')
          .map((tag) => tag.trim())
          .filter((tag) => tag.length > 0),
        project_id: projectId,
      });
      router.back();
    } catch (failure) {
      if (failure instanceof ApiError) {
        setError(failure.status !== undefined ? failure.detail : failure.message);
      } else {
        setError(failure instanceof Error ? failure.message : String(failure));
      }
      setSaving(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text style={styles.heading} accessibilityRole="header">
          New note
        </Text>
        <NoteFields value={value} onChange={setValue} />
        <View style={styles.group}>
          <Pressable
            accessibilityRole="radio"
            accessibilityLabel="Where: Personal"
            accessibilityState={{ selected: projectId === null }}
            onPress={() => setProjectId(null)}
            style={[styles.choice, projectId === null && styles.choiceSelected]}
          >
            <Text style={projectId === null ? styles.choiceTextSelected : styles.choiceText}>
              Personal
            </Text>
          </Pressable>
          {projects.map((project) => {
            const selected = projectId === project.id;
            return (
              <Pressable
                key={project.id}
                accessibilityRole="radio"
                accessibilityLabel={`Where: ${project.name}`}
                accessibilityState={{ selected }}
                onPress={() => setProjectId(project.id)}
                style={[styles.choice, selected && styles.choiceSelected]}
              >
                <Text style={selected ? styles.choiceTextSelected : styles.choiceText}>
                  {project.name}
                </Text>
              </Pressable>
            );
          })}
        </View>
        {error !== null && <Text style={styles.error}>{error}</Text>}
        <View style={styles.actions}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Create note"
            disabled={saving}
            onPress={create}
            style={[styles.button, styles.primary]}
          >
            <Text style={styles.primaryText}>Create note</Text>
          </Pressable>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Cancel"
            onPress={() => router.back()}
            style={[styles.button, styles.secondary]}
          >
            <Text style={styles.secondaryText}>Cancel</Text>
          </Pressable>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  content: {
    padding: 16,
    gap: 16,
  },
  heading: {
    fontSize: 24,
    fontWeight: '700',
    color: '#111827',
  },
  group: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  choice: {
    borderWidth: 1,
    borderColor: '#9ca3af',
    borderRadius: 16,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  choiceSelected: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  choiceText: {
    color: '#111827',
  },
  choiceTextSelected: {
    color: '#ffffff',
  },
  error: {
    color: '#b91c1c',
  },
  actions: {
    flexDirection: 'row',
    gap: 12,
  },
  button: {
    borderRadius: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  primary: {
    backgroundColor: '#2563eb',
  },
  primaryText: {
    color: '#ffffff',
    fontWeight: '600',
  },
  secondary: {
    borderWidth: 1,
    borderColor: '#9ca3af',
  },
  secondaryText: {
    color: '#111827',
  },
});