import { useCallback, useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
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

function parseTags(text: string): string[] {
  return text
    .split(',')
    .map((tag) => tag.trim())
    .filter((tag) => tag.length > 0);
}

function sameList(a: string[], b: string[]): boolean {
  return a.length === b.length && a.every((item, index) => item === b[index]);
}

function toValue(task: ProjectTask): ProjectTaskValue {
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

function paramValue(raw: string | string[] | undefined): number {
  const text = Array.isArray(raw) ? raw[0] : raw;
  return Number(text);
}

export default function EditProjectTask() {
  const router = useRouter();
  const params = useLocalSearchParams<{ id: string; taskId: string }>();
  const id = paramValue(params.id);
  const taskId = paramValue(params.taskId);

  const [role, setRole] = useState<Role | null>(null);
  const [members, setMembers] = useState<Member[]>([]);
  const [milestones, setMilestones] = useState<Milestone[]>([]);
  const [task, setTask] = useState<ProjectTask | null>(null);
  const [value, setValue] = useState<ProjectTaskValue | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const target = useMemo(
    () => ({ type: 'task' as const, projectId: id, taskId }),
    [id, taskId],
  );

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [project, memberList, milestoneList, loaded] = await Promise.all([
          getProject(id),
          listMembers(id).catch((): Member[] => []),
          listMilestones(id).catch((): Milestone[] => []),
          getProjectTask(id, taskId),
        ]);
        if (!active) return;
        if (loaded === null) {
          router.back();
          return;
        }
        setRole(project.role);
        setMembers(memberList);
        setMilestones(milestoneList);
        setTask(loaded);
        setValue(toValue(loaded));
        setLoading(false);
      } catch (e) {
        if (!active) return;
        setError(e instanceof Error ? e.message : String(e));
        setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [id, taskId, router]);

  const reloadRole = useCallback(async () => {
    try {
      const project = await getProject(id);
      setRole(project.role);
    } catch {
      // the role stays as it was when the refresh fails
    }
  }, [id]);

  const save = async () => {
    if (!task || !value || saving) return;
    const title = value.title.trim();
    if (title.length === 0) {
      setError('A title is needed.');
      return;
    }
    const description = value.description.trim();
    const tags = parseTags(value.tags);
    const changes: ProjectTaskChanges = {};
    if (title !== task.title) changes.title = title;
    if (description !== task.description) changes.description = description;
    if (value.status !== task.status) changes.status = value.status;
    if (value.priority !== task.priority) changes.priority = value.priority;
    if (value.due_date !== task.due_date) changes.due_date = value.due_date;
    if (value.assignee_id !== task.assignee_id) changes.assignee_id = value.assignee_id;
    if (value.milestone_id !== task.milestone_id) changes.milestone_id = value.milestone_id;
    if (!sameList(tags, task.tags)) changes.tags = tags;

    setError(null);
    if (Object.keys(changes).length === 0) {
      router.back();
      return;
    }
    setSaving(true);
    try {
      await updateProjectTask(id, taskId, changes);
      router.back();
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) {
        router.back();
        return;
      }
      setError(failureText(e));
      if (e instanceof ApiError && e.status === 403) {
        await reloadRole();
      }
      setSaving(false);
    }
  };

  const readOnly = role === 'viewer';

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text accessibilityRole="header" style={styles.heading}>
        Edit project task
      </Text>
      {loading ? null : (
        <>
          {task && value ? (
            <ProjectTaskFields
              value={value}
              onChange={setValue}
              members={members}
              milestones={milestones}
              readOnly={readOnly}
            />
          ) : null}
          {task ? (
            <View style={styles.buttons}>
              {role !== 'viewer' ? (
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel="Save"
                  onPress={() => void save()}
                  style={styles.primary}
                >
                  <Text style={styles.primaryText}>Save</Text>
                </Pressable>
              ) : null}
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Cancel"
                onPress={() => router.back()}
                style={styles.secondary}
              >
                <Text style={styles.secondaryText}>Cancel</Text>
              </Pressable>
            </View>
          ) : null}
          {error !== null ? <Text style={styles.error}>{error}</Text> : null}
          {task ? (
            <>
              <CommentList target={target} />
              <ContactLinks target={target} />
            </>
          ) : null}
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 16,
    gap: 12,
  },
  heading: {
    fontSize: 22,
    fontWeight: '700',
  },
  buttons: {
    flexDirection: 'row',
    gap: 8,
  },
  primary: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  primaryText: {
    color: '#ffffff',
    fontWeight: '600',
  },
  secondary: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 8,
    backgroundColor: '#e5e7eb',
  },
  secondaryText: {
    color: '#111827',
    fontWeight: '600',
  },
  error: {
    color: '#b91c1c',
  },
});