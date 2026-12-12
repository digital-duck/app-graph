import { Pressable, StyleSheet, Text } from 'react-native'
import type { Contact } from '../contactsApi'

export function ContactRow(props: { contact: Contact; onOpen: () => void }) {
  const { contact, onOpen } = props
  const organisation = contact.organisation?.trim()
  const jobTitle = contact.job_title?.trim()
  const tags = contact.tags ?? []

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Open ${contact.name}`}
      onPress={onOpen}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <Text style={styles.name}>{contact.name}</Text>
      <Text style={styles.detail}>{`Kind: ${contact.kind}`}</Text>
      <Text style={styles.detail}>{contact.project_name ?? 'Personal'}</Text>
      {organisation ? <Text style={styles.detail}>{contact.organisation}</Text> : null}
      {jobTitle ? <Text style={styles.detail}>{contact.job_title}</Text> : null}
      {tags.length > 0 ? <Text style={styles.detail}>{`Tags: ${tags.join(', ')}`}</Text> : null}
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
    backgroundColor: '#eee',
  },
  name: {
    fontSize: 17,
    fontWeight: '600',
    marginBottom: 4,
  },
  detail: {
    fontSize: 14,
    color: '#555',
    marginTop: 2,
  },
})