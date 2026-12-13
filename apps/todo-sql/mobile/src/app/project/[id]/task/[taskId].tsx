import { useCallback, useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { ApiError } from '../../../../http';
import { getProject } from '../../../../projectsApi';
import type { Role } from '../../../../projectsApi';
import { getProjectTask, updateProjectTask } from '../../../../projectTasksApi';
import type { ProjectTask, ProjectTaskChanges } from '../../../../projectTasksApi';
import { listMembers, listMilestones } from '../../../../teamApi';
import type { Member, Milestone } from '../../../../teamApi';
import { ProjectTaskFields } from '../../../../components/ProjectTaskFields';
import type { ProjectTaskValue } from '../../../../components/ProjectTaskFields';
import { CommentList } from '../../../../components/CommentList';
import { ContactLinks } from '../../../../components/ContactLinks';

function splitTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0);
}

function sameList(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((item, index) => item === b[index]);
}

function valueFromTask(task: ProjectTask): ProjectTaskValue {
  return {
    title: task.title,
    description: task.description,
    status: task.status,
    priority: task.priority,
    due_date: task.due_date,
    assignee_id: task.assignee_id,
    milestone_id: task.milestone_id,
    tags: task.tags.join(', '),
  };
}

function failureText(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

export default function EditProjectTask() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string; taskId: string }>();
  const projectId = Number(params.id);
  const taskId = Number(params.taskId);

  const [loaded, setLoaded] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [role, setRole] = useState<Role | null>(null);
  const [task, setTask] = useState<ProjectTask | null>(null);
  const [value, setValue] = useState<ProjectTaskValue | null>(null);
  const [members, setMembers] = useState<Member[]>([]);
  const [milestones, setMilestones] = useState<Milestone[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const commentTarget = useMemo(
    () => ({ type: 'task' as const, projectId, taskId }),
    [projectId, taskId],
  );

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [project, memberList, milestoneList, loadedTask] = await Promise.all([
          getProject(projectId),
          listMembers(projectId).catch((): Member[] => []),
          listMilestones(projectId).catch((): Milestone[] => []),
          getProjectTask(projectId, taskId),
        ]);
        if (!active) return;
        if (loadedTask === null) {
          router.back();
          return;
        }
        setRole(project.role);
        setMembers(memberList);
        setMilestones(milestoneList);
        setTask(loadedTask);
        setValue(valueFromTask(loadedTask));
        setLoaded(true);
      } catch (failure) {
        if (!active) return;
        setLoadError(failureText(failure));
      }
    })();
    return () => {
      active = false;
    };
  }, [projectId, taskId]); // eslint-disable-line react-hooks/exhaustive-deps

  const reloadRole = useCallback(async () => {
    try {
      const project = await getProject(projectId);
      setRole(project.role);
    } catch {
      // the role already known stays
    }
  }, [projectId]);

  const save = async () => {
    if (!task || !value || saving) return;
    const title = value.title.trim();
    if (title.length === 0) {
      setError('A title is needed.');
      return;
    }
    const changes: ProjectTaskChanges = {};
    if (title !== task.title) changes.title = title;
    const description = value.description.trim();
    if (description !== task.description) changes.description = description;
    if (value.status !== task.status) changes.status = value.status;
    if (value.priority !== task.priority) changes.priority = value.priority;
    if (value.due_date !== task.due_date) changes.due_date = value.due_date;
    if (value.assignee_id !== task.assignee_id) changes.assignee_id = value.assignee_id;
    if (value.milestone_id !== task.milestone_id) changes.milestone_id = value.milestone_id;
    const tags = splitTags(value.tags);
    if (!sameList(tags, task.tags)) changes.tags = tags;

    if (Object.keys(changes).length === 0) {
      router.back();
      return;
    }

    setError(null);
    setSaving(true);
    try {
      await updateProjectTask(projectId, taskId, changes);
      router.back();
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 404) {
        router.back();
        return;
      }
      setError(failureText(failure));
      if (failure instanceof ApiError && failure.status === 403) {
        await reloadRole();
      }
    } finally {
      setSaving(false);
    }
  };

  const readOnly = role === 'viewer';

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text accessibilityRole="header" style={styles.heading}>
          Edit project task
        </Text>
        {loadError !== null ? <Text style={styles.error}>{loadError}</Text> : null}
        {loaded && value !== null ? (
          <>
            <ProjectTaskFields
              value={value}
              onChange={setValue}
              members={members}
              milestones={milestones}
              readOnly={readOnly}
            />
            <View style={styles.buttons}>
              {!readOnly ? (
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel="Save"
                  onPress={() => void save()}
                  style={[styles.button, styles.primary]}
                >
                  <Text style={styles.primaryText}>Save</Text>
                </Pressable>
              ) : null}
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Cancel"
                onPress={() => router.back()}
                style={[styles.button, styles.secondary]}
              >
                <Text style={styles.secondaryText}>Cancel</Text>
              </Pressable>
            </View>
            {error !== null ? <Text style={styles.error}>{error}</Text> : null}
            <CommentList target={commentTarget} />
            <ContactLinks target={commentTarget} />
          </>
        ) : null}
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
  heading: {
    fontSize: 22,
    fontWeight: '700',
    color: '#111827',
  },
  buttons: {
    flexDirection: 'row',
    gap: 8,
  },
  button: {
    paddingVertical: 10,
    paddingHorizontal: 18,
    borderRadius: 8,
  },
  primary: {
    backgroundColor: '#2563eb',
  },
  primaryText: {
    color: '#ffffff',
    fontWeight: '600',
  },
  secondary: {
    backgroundColor: '#e5e7eb',
  },
  secondaryText: {
    color: '#111827',
    fontWeight: '500',
  },
  error: {
    color: '#b91c1c',
  },
});