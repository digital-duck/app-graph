import { useCallback, useEffect, useRef, useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { linkContact, listLinks, unlinkContact } from '../linksApi';
import type { ContactRef, LinkList, LinkTarget } from '../linksApi';
import { ApiError } from '../http';
import { Dropdown } from './Dropdown';

const NO_CANDIDATES_TEXT =
  'No contacts to link. Contacts must belong to the same project (or be personal, for a personal note).';
const CHOOSE_LABEL = 'Choose a contact';

function describeError(error: unknown): string {
  if (error instanceof ApiError && error.status !== undefined) {
    return error.detail;
  }
  return error instanceof Error ? error.message : String(error);
}

function needsReload(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 403 || error.status === 404);
}

export function ContactLinks({ target }: { target: LinkTarget }) {
  const router = useRouter();
  const [canLink, setCanLink] = useState(false);
  const [items, setItems] = useState<ContactRef[]>([]);
  const [candidates, setCandidates] = useState<ContactRef[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pickerShown, setPickerShown] = useState(false);
  const [chosen, setChosen] = useState('');

  const targetRef = useRef(target);
  targetRef.current = target;
  const requestId = useRef(0);
  const targetKey = JSON.stringify(target);

  const apply = useCallback((list: LinkList) => {
    setCanLink(list.can_link);
    setItems(list.items);
    setCandidates(list.candidates);
    setLoaded(true);
    setLoadFailed(false);
  }, []);

  const reload = useCallback(async () => {
    const id = ++requestId.current;
    try {
      const list = await listLinks(targetRef.current);
      if (id === requestId.current) {
        apply(list);
      }
    } catch (e) {
      if (id === requestId.current) {
        setError(e instanceof Error ? e.message : String(e));
        setLoadFailed(true);
        setLoaded(true);
      }
    }
  }, [apply]);

  useEffect(() => {
    setError(null);
    setLoaded(false);
    setLoadFailed(false);
    setItems([]);
    setCandidates([]);
    setCanLink(false);
    setPickerShown(false);
    setChosen('');
    void reload();
    return () => {
      requestId.current += 1;
    };
  }, [targetKey, reload]);

  const handleLink = async () => {
    if (chosen === '') {
      return;
    }
    setError(null);
    try {
      const list = await linkContact(targetRef.current, Number(chosen));
      requestId.current += 1;
      apply(list);
      setChosen('');
      setPickerShown(false);
    } catch (e) {
      setError(describeError(e));
      if (needsReload(e)) {
        await reload();
      }
    }
  };

  const performUnlink = async (contact: ContactRef) => {
    setError(null);
    try {
      await unlinkContact(targetRef.current, contact.id);
      await reload();
    } catch (e) {
      setError(describeError(e));
      if (needsReload(e)) {
        await reload();
      }
    }
  };

  const confirmUnlink = (contact: ContactRef) => {
    Alert.alert('Unlink contact', `Unlink "${contact.name}"?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Unlink',
        style: 'destructive',
        onPress: () => {
          void performUnlink(contact);
        },
      },
    ]);
  };

  const options = [
    { value: '', label: CHOOSE_LABEL },
    ...candidates.map((c) => ({ value: String(c.id), label: c.name })),
  ];

  return (
    <View style={styles.container}>
      <View style={styles.headerRow}>
        <Text accessibilityRole="header" style={styles.heading}>
          Contacts
        </Text>
        {canLink && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Link contact"
            onPress={() => setPickerShown((shown) => !shown)}
            style={styles.addButton}
          >
            <Text style={styles.addButtonText}>+</Text>
          </Pressable>
        )}
      </View>

      {error !== null && <Text style={styles.error}>{error}</Text>}

      {pickerShown && !loadFailed && (
        <View style={styles.picker}>
          {candidates.length === 0 && <Text style={styles.hint}>{NO_CANDIDATES_TEXT}</Text>}
          <Dropdown label="Contact" options={options} value={chosen} onChange={setChosen} />
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Link"
            onPress={() => {
              void handleLink();
            }}
            style={styles.linkButton}
          >
            <Text style={styles.linkButtonText}>Link</Text>
          </Pressable>
        </View>
      )}

      {!loadFailed &&
        items.map((contact) => (
          <View key={contact.id} style={styles.row}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={`Open contact ${contact.name}`}
              onPress={() => router.push(`contact/${contact.id}`)}
              style={styles.rowMain}
            >
              <Text style={styles.name}>{contact.name}</Text>
              {contact.organisation.trim() !== '' && (
                <Text style={styles.detail}>{contact.organisation}</Text>
              )}
              {!!contact.email && <Text style={styles.detail}>{contact.email}</Text>}
              {!!contact.phone && <Text style={styles.detail}>{contact.phone}</Text>}
            </Pressable>
            {canLink && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={`Unlink ${contact.name}`}
                onPress={() => confirmUnlink(contact)}
                style={styles.unlinkButton}
              >
                <Text style={styles.unlinkText}>Unlink</Text>
              </Pressable>
            )}
          </View>
        ))}

      {loaded && !loadFailed && error === null && items.length === 0 && (
        <Text style={styles.hint}>No contacts linked.</Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginVertical: 12,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  heading: {
    fontSize: 18,
    fontWeight: '600',
    color: '#111111',
    marginRight: 10,
  },
  addButton: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: '#1a56db',
    alignItems: 'center',
    justifyContent: 'center',
  },
  addButtonText: {
    color: '#ffffff',
    fontSize: 18,
    lineHeight: 20,
    fontWeight: '600',
  },
  error: {
    color: '#b00020',
    marginBottom: 8,
  },
  picker: {
    marginBottom: 12,
    gap: 8,
  },
  hint: {
    color: '#666666',
    fontSize: 14,
  },
  linkButton: {
    alignSelf: 'flex-start',
    backgroundColor: '#1a56db',
    borderRadius: 8,
    paddingVertical: 8,
    paddingHorizontal: 16,
  },
  linkButtonText: {
    color: '#ffffff',
    fontWeight: '600',
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 8,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#d0d0d0',
  },
  rowMain: {
    flex: 1,
    paddingRight: 8,
  },
  name: {
    fontSize: 16,
    fontWeight: '500',
    color: '#111111',
  },
  detail: {
    fontSize: 13,
    color: '#555555',
  },
  unlinkButton: {
    paddingVertical: 6,
    paddingHorizontal: 10,
  },
  unlinkText: {
    color: '#b00020',
    fontWeight: '600',
  },
});