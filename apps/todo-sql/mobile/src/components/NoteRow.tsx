import { Pressable, StyleSheet, Text } from 'react-native'
import type { ReactElement } from 'react'
import type { Note } from '../notesApi'

const PREVIEW_LENGTH = 120

function buildPreview(body: string | null | undefined): string {
  const trimmed = (body ?? '').trim()
  if (trimmed.length === 0) return ''
  if (trimmed.length <= PREVIEW_LENGTH) return trimmed
  return `${trimmed.slice(0, PREVIEW_LENGTH)}...`
}

export function NoteRow(props: { note: Note; onOpen: () => void }): ReactElement {
  const { note, onOpen } = props
  const scope = note.project_name ?? 'Personal'
  const tags = note.tags ?? []
  const preview = buildPreview(note.body)

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Open ${note.title}`}
      onPress={onOpen}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <Text style={styles.title}>{note.title}</Text>
      <Text style={styles.meta}>{`Kind: ${note.kind}`}</Text>
      <Text style={styles.meta}>{scope}</Text>
      {tags.length > 0 ? <Text style={styles.meta}>{`Tags: ${tags.join(', ')}`}</Text> : null}
      {preview.length > 0 ? <Text style={styles.body}>{preview}</Text> : null}
    </Pressable>
  )
}

const styles = StyleSheet.create({
  row: {
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#ccc',
    backgroundColor: '#fff',
  },
  pressed: {
    opacity: 0.6,
  },
  title: {
    fontSize: 16,
    fontWeight: '600',
    color: '#111',
  },
  meta: {
    fontSize: 13,
    color: '#555',
    marginTop: 2,
  },
  body: {
    fontSize: 14,
    color: '#333',
    marginTop: 6,
  },
})