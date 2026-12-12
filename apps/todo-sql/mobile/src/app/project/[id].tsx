import { useCallback, useEffect, useState } from 'react';
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ApiError } from '../../http';
import {
  PROJECT_STATUS_NAMES,
  ROLE_NAMES,
  deleteProject,
  getProject,
  listProjectProgress,
  updateProject,
  type Project,
  type ProjectInput,
  type ProjectProgress,
} from '../../projectsApi';
import { ProgressBar } from '../../components/ProgressBar';
import { ProjectForm } from '../../components/ProjectForm';

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function ProjectDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const rawId = Array.isArray(params.id) ? params.id[0] : params.id;
  const id = Number(rawId);

  const [project, setProject] = useState<Project | null>(null);
  const [progress, setProgress] = useState<ProjectProgress[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    const progressCall = listProjectProgress().catch((): ProjectProgress[] => []);
    Promise.all([getProject(id), progressCall])
      .then(([loaded, loadedProgress]) => {
        if (!active) return;
        setProject(loaded);
        setProgress(loadedProgress);
        setLoading(false);
      })
      .catch((error: unknown) => {
        if (!active) return;
        setLoadError(
          error instanceof ApiError && error.status === 404
            ? 'Project not found.'
            : messageOf(error),
        );
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const handleSave = useCallback(
    async (input: ProjectInput) => {
      setFormError(null);
      setNotice(null);
      try {
        const saved = await updateProject(id, input);
        setProject(saved);
        setEditing(false);
      } catch (error) {
        if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
          setNotice(error.detail);
          try {
            setProject(await getProject(id));
          } catch {
            // the notice already explains the failure; keep the last known project
          }
        } else if (error instanceof ApiError && error.status !== undefined) {
          setFormError(error.detail);
        } else {
          setFormError(messageOf(error));
        }
      }
    },
    [id],
  );

  const confirmDelete = useCallback(
    async () => {
      setDeleteError(null);
      try {
        await deleteProject(id);
        router.replace('/projects');
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) {
          router.replace('/projects');
        } else {
          setDeleteError(messageOf(error));
        }
      }
    },
    [id, router],
  );

  const handleDelete = () => {
    if (!project) return;
    Alert.alert('Delete project', `Delete "${project.name}" and all its tasks?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void confirmDelete() },
    ]);
  };

  const backButton = (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Back"
      onPress={() => router.back()}
      style={styles.back}
    >
      <Text style={styles.backText}>Back</Text>
    </Pressable>
  );

  if (loading) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.content}>{backButton}</View>
      </SafeAreaView>
    );
  }

  if (loadError !== null || !project) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.content}>
          {backButton}
          <Text style={styles.error}>{loadError ?? 'Project not found.'}</Text>
        </View>
      </SafeAreaView>
    );
  }

  const projectProgress = progress.find((item) => item.project_id === project.id);
  const canEdit = project.role === 'owner' || project.role === 'manager';
  const canDelete = project.role === 'owner';

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content}>
        {backButton}
        {notice ? <Text style={styles.error}>{notice}</Text> : null}
        {editing ? (
          <ProjectForm
            initial={project}
            submitLabel="Save"
            error={formError}
            onSave={(input) => void handleSave(input)}
            onCancel={() => {
              setEditing(false);
              setFormError(null);
            }}
          />
        ) : (
          <View style={styles.fields}>
            <Text accessibilityRole="header" style={styles.title}>
              {project.name}
            </Text>
            <Text style={styles.text}>{PROJECT_STATUS_NAMES[project.status]}</Text>
            {project.description !== '' ? (
              <Text style={styles.text}>{project.description}</Text>
            ) : null}
            {project.start_date ? (
              <Text style={styles.text}>{`Starts ${project.start_date}`}</Text>
            ) : null}
            {project.due_date ? (
              <Text style={styles.text}>{`Due ${project.due_date}`}</Text>
            ) : null}
            <Text style={styles.text}>{`Your role: ${ROLE_NAMES[project.role]}`}</Text>
            {projectProgress ? (
              <View style={styles.progress}>
                <ProgressBar
                  percent={projectProgress.percent_done}
                  label={`${projectProgress.name}: ${projectProgress.percent_done}% done`}
                />
                <Text style={styles.text}>
                  {`${projectProgress.done} of ${projectProgress.total} done`}
                </Text>
              </View>
            ) : null}
          </View>
        )}
        {canEdit && !editing ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Edit project"
            onPress={() => {
              setNotice(null);
              setFormError(null);
              setEditing(true);
            }}
            style={styles.primary}
          >
            <Text style={styles.primaryText}>Edit project</Text>
          </Pressable>
        ) : null}
        {canDelete ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Delete project"
            onPress={handleDelete}
            style={styles.danger}
          >
            <Text style={styles.primaryText}>Delete project</Text>
          </Pressable>
        ) : null}
        {deleteError ? <Text style={styles.error}>{deleteError}</Text> : null}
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
    gap: 12,
  },
  back: {
    alignSelf: 'flex-start',
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  backText: {
    fontSize: 16,
    color: '#111827',
  },
  fields: {
    gap: 8,
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    color: '#111827',
  },
  text: {
    fontSize: 16,
    color: '#374151',
  },
  progress: {
    gap: 6,
  },
  error: {
    color: '#b91c1c',
    fontSize: 14,
  },
  primary: {
    alignSelf: 'flex-start',
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 6,
    backgroundColor: '#2563eb',
  },
  danger: {
    alignSelf: 'flex-start',
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 6,
    backgroundColor: '#b91c1c',
  },
  primaryText: {
    color: '#ffffff',
    fontSize: 16,
  },
});