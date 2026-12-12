import { useEffect, useState } from 'react'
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
  type Project,
  type ProjectInput,
  type ProjectProgress,
} from '../../projectsApi'
import { MemberList } from '../../components/MemberList'
import { MilestoneList } from '../../components/MilestoneList'
import { ProgressBar } from '../../components/ProgressBar'
import { ProjectForm } from '../../components/ProjectForm'

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export default function ProjectDetail() {
  const router = useRouter()
  const params = useLocalSearchParams<{ id: string }>()
  const id = Number(params.id)

  const [project, setProject] = useState<Project | null>(null)
  const [progress, setProgress] = useState<ProjectProgress | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [editing, setEditing] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getProject(id)
      .then((loaded) => {
        if (!cancelled) {
          setProject(loaded)
          setLoadError(null)
        }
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
      .then((all) => {
        if (!cancelled) setProgress(all.find((item) => item.project_id === id) ?? null)
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [id])

  const save = async (input: ProjectInput) => {
    try {
      const saved = await updateProject(id, input)
      setProject(saved)
      setEditing(false)
      setNotice(null)
      setFormError(null)
    } catch (error) {
      if (error instanceof ApiError && (error.status === 403 || error.status === 404)) {
        setNotice(error.detail)
        setFormError(null)
        try {
          setProject(await getProject(id))
        } catch {
          // the notice already explains the failure
        }
      } else if (error instanceof ApiError && error.status !== undefined) {
        setFormError(error.detail)
      } else {
        setFormError(messageOf(error))
      }
    }
  }

  const confirmDelete = () => {
    if (!project) return
    Alert.alert('Delete project', `Delete "${project.name}" and all its tasks?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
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
        },
      },
    ])
  }

  const canEdit = project?.role === 'owner' || project?.role === 'manager'
  const isOwner = project?.role === 'owner'

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Back"
          onPress={() => router.back()}
          style={styles.back}
        >
          <Text>Back</Text>
        </Pressable>
        {loadError !== null && <Text style={styles.error}>{loadError}</Text>}
        {project !== null && (
          <>
            {notice !== null && <Text style={styles.error}>{notice}</Text>}
            {editing ? (
              <ProjectForm
                initial={project}
                submitLabel="Save"
                error={formError}
                onSave={save}
                onCancel={() => {
                  setEditing(false)
                  setFormError(null)
                }}
              />
            ) : (
              <View style={styles.fields}>
                <Text accessibilityRole="header" style={styles.title}>
                  {project.name}
                </Text>
                <Text>{PROJECT_STATUS_NAMES[project.status]}</Text>
                {project.description !== '' && <Text>{project.description}</Text>}
                {project.start_date !== null && <Text>{`Starts ${project.start_date}`}</Text>}
                {project.due_date !== null && <Text>{`Due ${project.due_date}`}</Text>}
                <Text>{`Your role: ${ROLE_NAMES[project.role]}`}</Text>
                {progress !== null && (
                  <>
                    <ProgressBar
                      percent={progress.percent_done}
                      label={`${progress.name}: ${progress.percent_done}% done`}
                    />
                    <Text>{`${progress.done} of ${progress.total} done`}</Text>
                  </>
                )}
                {canEdit && (
                  <Pressable
                    accessibilityRole="button"
                    accessibilityLabel="Edit project"
                    onPress={() => {
                      setNotice(null)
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
                    onPress={confirmDelete}
                    style={styles.button}
                  >
                    <Text>Delete project</Text>
                  </Pressable>
                )}
                {deleteError !== null && <Text style={styles.error}>{deleteError}</Text>}
              </View>
            )}
            {!editing && (
              <>
                <MemberList projectId={project.id} role={project.role} />
                <MilestoneList projectId={project.id} role={project.role} />
              </>
            )}
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
  },
  content: {
    padding: 16,
    gap: 16,
  },
  back: {
    alignSelf: 'flex-start',
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 6,
    backgroundColor: '#e5e7eb',
  },
  fields: {
    gap: 8,
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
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