import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { ContactFields, type ContactValue } from '../../components/ContactFields';
import { createContact, type ContactInput } from '../../contactsApi';
import { ApiError } from '../../http';
import { listProjects, type Project } from '../../projectsApi';

const ALLOWED_ROLES: Project['role'][] = ['owner', 'manager', 'member'];

const INITIAL_VALUE: ContactValue = {
  kind: 'person',
  name: '',
  organisation: '',
  job_title: '',
  notes: '',
  tags: '',
  details: [],
};

export default function NewContact() {
  const router = useRouter();
  const [value, setValue] = useState<ContactValue>(INITIAL_VALUE);
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    let active = true;
    listProjects()
      .then((all) => {
        if (active) {
          setProjects(all.filter((project) => ALLOWED_ROLES.includes(project.role)));
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const create = async () => {
    const name = value.name.trim();
    if (name.length === 0) {
      setError('A name is needed.');
      return;
    }
    const input: ContactInput = {
      name,
      kind: value.kind,
      organisation: value.organisation.trim(),
      job_title: value.job_title.trim(),
      notes: value.notes.trim(),
      tags: value.tags
        .split(',')
        .map((tag) => tag.trim())
        .filter((tag) => tag.length > 0),
      details: value.details
        .filter((detail) => detail.value.trim().length > 0)
        .map((detail) => ({
          kind: detail.kind,
          label: detail.label.trim(),
          value: detail.value.trim(),
        })),
      project_id: projectId,
    };
    setError(null);
    setSubmitting(true);
    try {
      await createContact(input);
      router.back();
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.status !== undefined ? e.detail : e.message);
      } else {
        setError(e instanceof Error ? e.message : String(e));
      }
      setSubmitting(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text accessibilityRole="header" style={styles.heading}>
          New contact
        </Text>

        <ContactFields value={value} onChange={setValue} />

        <Text style={styles.label}>Where</Text>
        <View style={styles.row}>
          <Pressable
            accessibilityRole="radio"
            accessibilityLabel="Where: Personal"
            accessibilityState={{ selected: projectId === null }}
            onPress={() => setProjectId(null)}
            style={[styles.chip, projectId === null && styles.chipSelected]}
          >
            <Text style={projectId === null ? styles.chipTextSelected : styles.chipText}>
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
                style={[styles.chip, selected && styles.chipSelected]}
              >
                <Text style={selected ? styles.chipTextSelected : styles.chipText}>
                  {project.name}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {error !== null && <Text style={styles.error}>{error}</Text>}

        <View style={styles.row}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Create contact"
            disabled={submitting}
            onPress={create}
            style={styles.primary}
          >
            <Text style={styles.primaryText}>Create contact</Text>
          </Pressable>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Cancel"
            onPress={() => router.back()}
            style={styles.secondary}
          >
            <Text style={styles.secondaryText}>Cancel</Text>
          </Pressable>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: '#fff' },
  content: { padding: 16, gap: 16 },
  heading: { fontSize: 24, fontWeight: '700' },
  label: { fontSize: 16, fontWeight: '600' },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#999',
  },
  chipSelected: { backgroundColor: '#2563eb', borderColor: '#2563eb' },
  chipText: { color: '#333' },
  chipTextSelected: { color: '#fff' },
  error: { color: '#b91c1c' },
  primary: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  primaryText: { color: '#fff', fontWeight: '600' },
  secondary: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  secondaryText: { color: '#2563eb' },
});