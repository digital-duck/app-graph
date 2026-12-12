import { useCallback, useEffect, useState } from 'react'
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { useLocalSearchParams, useRouter } from 'expo-router'
import { ApiError } from '../../http'
import {
  PROJECT_STATUS_NAMES,
  ROLE_NAMES,
  deleteProject,
  getProject,
  listProjectProgress,
  updateProject,
} from '../../projectsApi'
import type { Project, ProjectInput, ProjectProgress } from '../../projectsApi'
import { ProgressBar } from '../../components/ProgressBar'
import { ProjectForm } from '../../components/ProjectForm'
import { MemberList } from '../../components/MemberList'
import { MilestoneList } from '../../components/MilestoneList'

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export default function ProjectDetail() {
  const router = useRouter()
  const params = useLocalSearchParams<{ id: string }>()
  const id = Number(params.id)

  const [project, setProject] = useState<Project | null>(null)
  const [progress, setProgress] = useState<ProjectProgress[]>([])
  const [loadError, setLoadError] = useState<string | null>(null)
  const [editing, setEditing] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [noticeError, setNoticeError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getProject(id)
      .then((loaded) => {
        if (!cancelled) setProject(loaded)
      })
      .catch((error: unknown) => {
        if (cancelled) return
        if (error instanceof ApiError && error.status === 404) {
          setLoadError('Project not found.')
        } else {
          setLoadError(messageOf(error))
        }
      })
    listProjectProgress()
      .then((list) => {
        if (!cancelled) setProgress(list)
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [id])

  const save = useCallback(
    async (input: ProjectInput) => {
      try {
        const saved = await updateProject(id, input)
        setProject(saved)
        setEditing(false)
        setFormError(null)
        setNoticeError(null)
      } catch (error) {
        if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
          setNoticeError(error.detail)
          setFormError(null)
          try {
            setProject(await getProject(id))
          } catch {
            // the notice already explains the failure; keep the last known project
          }
        } else if (error instanceof ApiError && error.status !== undefined) {
          setFormError(error.detail)
        } else {
          setFormError(messageOf(error))
        }
      }
    },
    [id],
  )

  const performDelete = useCallback(async () => {
    try {
      await deleteProject(id)
      router.replace('/projects')
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        router.replace('/projects')
      } else {
        setDeleteError(messageOf(error))
      }
    }
  }, [id, router])

  const confirmDelete = (name: string) => {
    Alert.alert('Delete project', `Delete "${name}" and all its tasks?`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => void performDelete() },
    ])
  }

  const backButton = (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Back"
      onPress={() => router.back()}
      style={styles.button}
    >
      <Text>Back</Text>
    </Pressable>
  )

  if (loadError !== null) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.container}>
          {backButton}
          <Text style={styles.error}>{loadError}</Text>
        </View>
      </SafeAreaView>
    )
  }

  if (project === null) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.container}>{backButton}</View>
      </SafeAreaView>
    )
  }

  const canEdit = project.role === 'owner' || project.role === 'manager'
  const isOwner = project.role === 'owner'
  const projectProgress = progress.find((entry) => entry.project_id === project.id)

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        {backButton}
        {editing ? (
          <View>
            {noticeError !== null && <Text style={styles.error}>{noticeError}</Text>}
            <ProjectForm
              initial={{
                name: project.name,
                description: project.description,
                status: project.status,
                start_date: project.start_date,
                due_date: project.due_date,
              }}
              submitLabel="Save"
              error={formError}
              onSave={(input) => void save(input)}
              onCancel={() => {
                setEditing(false)
                setFormError(null)
              }}
            />
          </View>
        ) : (
          <View style={styles.fields}>
            {noticeError !== null && <Text style={styles.error}>{noticeError}</Text>}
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
                  label={`${projectProgress.name}: ${projectProgress.percent_done}% done`}
                />
                <Text>{`${projectProgress.done} of ${projectProgress.total} done`}</Text>
              </View>
            )}
            {canEdit && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Edit project"
                onPress={() => {
                  setNoticeError(null)
                  setFormError(null)
                  setEditing(true)
                }}
                style={styles.button}
              >
                <Text>Edit project</Text>
              </Pressable>
            )}
            {isOwner && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Delete project"
                onPress={() => confirmDelete(project.name)}
                style={styles.button}
              >
                <Text>Delete project</Text>
              </Pressable>
            )}
            {deleteError !== null && <Text style={styles.error}>{deleteError}</Text>}
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Tasks"
              onPress={() => router.push(`/project/${project.id}/tasks`)}
              style={styles.button}
            >
              <Text>Tasks</Text>
            </Pressable>
            <MemberList projectId={project.id} role={project.role} />
            <MilestoneList projectId={project.id} role={project.role} />
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
  },
  container: {
    padding: 16,
    gap: 12,
  },
  fields: {
    gap: 12,
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
  },
  progress: {
    gap: 6,
  },
  button: {
    alignSelf: 'flex-start',
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  error: {
    color: '#b91c1c',
  },
})