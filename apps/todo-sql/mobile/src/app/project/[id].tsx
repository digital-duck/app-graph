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
} from '../../projectsApi';
import type { Project, ProjectInput, ProjectProgress } from '../../projectsApi';
import { ActionButton } from '../../components/ActionButton';
import { MemberList } from '../../components/MemberList';
import { MilestoneList } from '../../components/MilestoneList';
import { ProgressBar } from '../../components/ProgressBar';
import { ProjectForm } from '../../components/ProjectForm';

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function ProjectDetail() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string }>();
  const projectId = Number(params.id);

  const [project, setProject] = useState<Project | null>(null);
  const [progress, setProgress] = useState<ProjectProgress[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [staleNotice, setStaleNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getProject(projectId)
      .then((loaded) => {
        if (active) {
          setProject(loaded);
          setLoadError(null);
        }
      })
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.status === 404) {
          setLoadError('Project not found.');
        } else {
          setLoadError(messageOf(error));
        }
      });
    listProjectProgress()
      .then((list) => {
        if (active) setProgress(list);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [projectId]);

  const save = useCallback(
    async (input: ProjectInput) => {
      setFormError(null);
      setStaleNotice(null);
      try {
        const saved = await updateProject(projectId, input);
        setProject(saved);
        setEditing(false);
      } catch (error) {
        if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
          setStaleNotice(error.detail);
          try {
            setProject(await getProject(projectId));
          } catch {
            return;
          }
        } else if (error instanceof ApiError && error.status !== undefined) {
          setFormError(error.detail);
        } else {
          setFormError(messageOf(error));
        }
      }
    },
    [projectId],
  );

  const remove = useCallback(async () => {
    setActionError(null);
    try {
      await deleteProject(projectId);
      router.replace('/projects');
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        router.replace('/projects');
      } else {
        setActionError(messageOf(error));
      }
    }
  }, [projectId, router]);

  const confirmDelete = (name: string) => {
    Alert.alert('Delete project', `Delete "${name}" and all its tasks?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void remove() },
    ]);
  };

  const back = <ActionButton label="Back" onPress={() => router.back()} />;

  if (loadError !== null) {
    return (
      <SafeAreaView style={styles.safe}>
        <ScrollView contentContainerStyle={styles.content}>
          {back}
          <Text style={styles.error}>{loadError}</Text>
        </ScrollView>
      </SafeAreaView>
    );
  }

  if (project === null) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.content}>{back}</View>
      </SafeAreaView>
    );
  }

  const projectProgress = progress.find((item) => item.project_id === project.id);
  const canEdit = project.role === 'owner' || project.role === 'manager';
  const canDelete = project.role === 'owner';

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content}>
        {back}
        {editing ? (
          <View>
            {staleNotice !== null && <Text style={styles.error}>{staleNotice}</Text>}
            <ProjectForm
              initial={project}
              submitLabel="Save"
              error={formError}
              onSave={(input) => void save(input)}
              onCancel={() => {
                setEditing(false);
                setFormError(null);
                setStaleNotice(null);
              }}
            />
          </View>
        ) : (
          <>
            <Text accessibilityRole="header" style={styles.title}>
              {project.name}
            </Text>
            <Text>{PROJECT_STATUS_NAMES[project.status]}</Text>
            {project.description !== '' && <Text>{project.description}</Text>}
            {project.start_date !== null && <Text>{`Starts ${project.start_date}`}</Text>}
            {project.due_date !== null && <Text>{`Due ${project.due_date}`}</Text>}
            <Text>{`Your role: ${ROLE_NAMES[project.role]}`}</Text>
            {projectProgress !== undefined && (
              <View style={styles.progress}>
                <ProgressBar
                  percent={projectProgress.percent_done}
                  label={`${project.name}: ${projectProgress.percent_done}% done`}
                />
                <Text>{`${projectProgress.done} of ${projectProgress.total} done`}</Text>
              </View>
            )}
            {staleNotice !== null && <Text style={styles.error}>{staleNotice}</Text>}
            {canEdit && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Edit project"
                onPress={() => {
                  setFormError(null);
                  setStaleNotice(null);
                  setEditing(true);
                }}
                style={styles.button}
              >
                <Text>Edit project</Text>
              </Pressable>
            )}
            {canDelete && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Delete project"
                onPress={() => confirmDelete(project.name)}
                style={styles.button}
              >
                <Text>Delete project</Text>
              </Pressable>
            )}
            {actionError !== null && <Text style={styles.error}>{actionError}</Text>}
            <ActionButton
              label="Tasks"
              onPress={() => router.push(`/project/${project.id}/tasks`)}
            />
            <MemberList projectId={project.id} role={project.role} />
            <MilestoneList projectId={project.id} role={project.role} />
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  content: { padding: 16, gap: 8 },
  title: { fontSize: 24, fontWeight: '700' },
  progress: { gap: 4 },
  button: {
    alignSelf: 'flex-start',
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  error: { color: '#b91c1c' },
});