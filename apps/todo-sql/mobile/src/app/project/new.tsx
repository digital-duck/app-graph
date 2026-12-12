// src/app/project/new.tsx
import { useState } from 'react'
import { StyleSheet, Text } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { useRouter } from 'expo-router'
import { createProject, type ProjectInput } from '../../projectsApi'
import { ApiError } from '../../http'
import { ProjectForm } from '../../components/ProjectForm'

export default function NewProject() {
  const router = useRouter()
  const [error, setError] = useState<string | null>(null)

  const save = async (input: ProjectInput) => {
    setError(null)
    try {
      const project = await createProject(input)
      router.replace(`/project/${project.id}`)
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.status !== undefined ? e.detail : e.message)
      } else if (e instanceof Error) {
        setError(e.message)
      } else {
        setError(String(e))
      }
    }
  }

  return (
    <SafeAreaView style={styles.container}>
      <Text accessibilityRole="header" style={styles.title}>
        New project
      </Text>
      <ProjectForm
        submitLabel="Create project"
        error={error}
        onSave={save}
        onCancel={() => router.back()}
      />
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    paddingHorizontal: 16,
    paddingTop: 16,
  },
})