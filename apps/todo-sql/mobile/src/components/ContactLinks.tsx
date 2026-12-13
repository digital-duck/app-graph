import { useCallback, useEffect, useMemo, useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import type { Href } from 'expo-router';
import { ApiError } from '../http';
import { linkContact, listLinks, unlinkContact } from '../linksApi';
import type { ContactRef, LinkList, LinkTarget } from '../linksApi';
import { Dropdown } from './Dropdown';

function failureText(error: unknown): string {
  if (error instanceof ApiError) {
    return error.status !== undefined ? error.detail : error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

function isStale(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 403 || error.status === 404);
}

export function ContactLinks({ target }: { target: LinkTarget }) {
  const router = useRouter();
  const [loaded, setLoaded] = useState(false);
  const [canLink, setCanLink] = useState(false);
  const [items, setItems] = useState<ContactRef[]>([]);
  const [candidates, setCandidates] = useState<ContactRef[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [chosen, setChosen] = useState('');

  const targetKey =
    target.type === 'task'
      ? `task:${target.projectId}:${target.taskId}`
      : `note:${target.noteId}`;

  const applyList = useCallback((list: LinkList) => {
    setCanLink(list.can_link);
    setItems(list.items);
    setCandidates(list.candidates);
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoaded(false);
    setLoadError(null);
    setActionError(null);
    setPickerOpen(false);
    setChosen('');
    listLinks(target)
      .then((list) => {
        if (cancelled) return;
        applyList(list);
        setLoaded(true);
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        setLoadError(failureText(error));
        setLoaded(true);
      });
    return () => {
      cancelled = true;
    };
    // target is tracked through targetKey so a new object with the same ids does not refetch
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [targetKey, applyList]);

  const reloadKeepingDetail = async () => {
    try {
      applyList(await listLinks(target));
    } catch {
      // the detail already shown stays
    }
  };

  const options = useMemo(
    () => [
      { value: '', label: 'Choose a contact' },
      ...candidates.map((candidate) => ({
        value: String(candidate.id),
        label: candidate.name,
      })),
    ],
    [candidates],
  );

  const submitLink = async () => {
    if (chosen === '') return;
    try {
      const list = await linkContact(target, Number(chosen));
      applyList(list);
      setChosen('');
      setPickerOpen(false);
      setActionError(null);
    } catch (error) {
      setActionError(failureText(error));
      if (isStale(error)) {
        await reloadKeepingDetail();
      }
    }
  };

  const performUnlink = async (contact: ContactRef) => {
    try {
      await unlinkContact(target, contact.id);
      setActionError(null);
      applyList(await listLinks(target));
    } catch (error) {
      setActionError(failureText(error));
      if (isStale(error)) {
        await reloadKeepingDetail();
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

  const failed = loadError !== null || actionError !== null;

  return (
    <View style={styles.container}>
      <View style={styles.headingRow}>
        <Text accessibilityRole="header" style={styles.heading}>
          Contacts
        </Text>
        {canLink && loadError === null && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Link contact"
            onPress={() => setPickerOpen((open) => !open)}
            style={styles.plusButton}
          >
            <Text style={styles.plusText}>+</Text>
          </Pressable>
        )}
      </View>

      {loadError !== null ? (
        <Text style={styles.error}>{loadError}</Text>
      ) : (
        <>
          {pickerOpen && (
            <View style={styles.pickerRow}>
              <Dropdown
                label="Contact"
                options={options}
                value={chosen}
                onChange={setChosen}
              />
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Link"
                onPress={() => {
                  void submitLink();
                }}
                style={styles.linkButton}
              >
                <Text style={styles.linkButtonText}>Link</Text>
              </Pressable>
            </View>
          )}
          {actionError !== null && <Text style={styles.error}>{actionError}</Text>}
          {loaded && items.length === 0 && !failed && (
            <Text style={styles.empty}>No contacts linked.</Text>
          )}
          {items.map((contact) => (
            <View key={contact.id} style={styles.itemRow}>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={`Open contact ${contact.name}`}
                onPress={() => router.push(`contact/${contact.id}` as Href)}
                style={styles.itemMain}
              >
                <Text style={styles.name}>{contact.name}</Text>
                {contact.organisation.trim().length > 0 && (
                  <Text style={styles.detail}>{contact.organisation}</Text>
                )}
                {contact.email ? <Text style={styles.detail}>{contact.email}</Text> : null}
                {contact.phone ? <Text style={styles.detail}>{contact.phone}</Text> : null}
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
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingVertical: 8,
  },
  headingRow: {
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
  plusButton: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: '#1a56db',
    alignItems: 'center',
    justifyContent: 'center',
  },
  plusText: {
    color: '#ffffff',
    fontSize: 18,
    lineHeight: 20,
    fontWeight: '600',
  },
  pickerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  linkButton: {
    marginLeft: 10,
    paddingVertical: 7,
    paddingHorizontal: 14,
    borderRadius: 8,
    backgroundColor: '#1a56db',
  },
  linkButtonText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '600',
  },
  error: {
    color: '#b00020',
    fontSize: 14,
    marginBottom: 8,
  },
  empty: {
    color: '#666666',
    fontSize: 14,
  },
  itemRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 6,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#d0d0d0',
  },
  itemMain: {
    flex: 1,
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
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#b00020',
    marginLeft: 8,
  },
  unlinkText: {
    color: '#b00020',
    fontSize: 13,
  },
});