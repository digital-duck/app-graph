import { useCallback, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import {
  CONTACT_KINDS,
  listContacts,
  listContactTags,
  type Contact,
  type ContactKind,
} from '../../contactsApi';
import { ContactRow } from '../../components/ContactRow';
import { Dropdown, type DropdownOption } from '../../components/Dropdown';
import { TagFilter } from '../../components/ListFilters';
import { ScreenHeader } from '../../components/ScreenHeader';
import { SearchBox } from '../../components/SearchBox';

const PAGE_SIZE = 20;

const KIND_OPTIONS: DropdownOption[] = [
  { value: '', label: 'All' },
  ...CONTACT_KINDS.map((kind) => ({ value: kind, label: kind })),
];

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function Contacts() {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [kind, setKind] = useState('');
  const [tag, setTag] = useState<string | null>(null);
  const [tags, setTags] = useState<string[]>([]);
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const requestId = useRef(0);

  const buildQuery = useCallback(
    (offset: number) => ({
      q: search,
      kind: kind === '' ? undefined : (kind as ContactKind),
      tag: tag ?? undefined,
      limit: PAGE_SIZE,
      offset,
    }),
    [search, kind, tag],
  );

  const load = useCallback(async () => {
    const id = ++requestId.current;
    listContactTags().then(
      (next) => {
        if (id === requestId.current) setTags(next);
      },
      () => {},
    );
    try {
      const page = await listContacts(buildQuery(0));
      if (id !== requestId.current) return;
      setContacts(page.items);
      setTotal(page.total);
      setError(null);
    } catch (e) {
      if (id !== requestId.current) return;
      setContacts([]);
      setTotal(0);
      setError(messageOf(e));
    }
  }, [buildQuery]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }, [load]);

  const loadMore = useCallback(async () => {
    const id = requestId.current;
    try {
      const page = await listContacts(buildQuery(contacts.length));
      if (id !== requestId.current) return;
      setContacts((current) => [...current, ...page.items]);
      setTotal(page.total);
      setError(null);
    } catch (e) {
      if (id !== requestId.current) return;
      setError(messageOf(e));
    }
  }, [buildQuery, contacts.length]);

  const filtered = search.trim() !== '' || kind !== '' || tag !== null;

  return (
    <SafeAreaView style={styles.screen}>
      <ScreenHeader
        title="Contacts"
        addLabel="Add contact"
        onAdd={() => router.push('/contact/new' as never)}
      />
      <View style={styles.filters}>
        <SearchBox value={search} onChangeText={setSearch} placeholder="Search contacts" />
        <View style={styles.dropdownRow}>
          <Dropdown label="Type" options={KIND_OPTIONS} value={kind} onChange={setKind} />
          <TagFilter tags={tags} value={tag} onChange={setTag} />
        </View>
      </View>
      <Text style={styles.total}>{`Contacts: ${total}`}</Text>
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      <FlatList
        testID="contact-list"
        data={contacts}
        keyExtractor={(item) => String(item.id)}
        refreshing={refreshing}
        onRefresh={onRefresh}
        renderItem={({ item }) => (
          <ContactRow
            contact={item}
            onOpen={() => router.push(`/contact/${item.id}` as never)}
          />
        )}
        ListEmptyComponent={
          error === null ? (
            <Text style={styles.empty}>{filtered ? 'Nothing matches.' : 'No contacts yet.'}</Text>
          ) : undefined
        }
        ListFooterComponent={
          contacts.length < total ? (
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Load more"
              onPress={() => {
                void loadMore();
              }}
              style={styles.loadMore}
            >
              <Text style={styles.loadMoreText}>Load more</Text>
            </Pressable>
          ) : undefined
        }
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#fff',
  },
  filters: {
    paddingHorizontal: 16,
    gap: 8,
  },
  dropdownRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  total: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    fontSize: 14,
    color: '#555',
  },
  error: {
    paddingHorizontal: 16,
    paddingBottom: 8,
    color: '#b91c1c',
  },
  empty: {
    padding: 16,
    textAlign: 'center',
    color: '#555',
  },
  loadMore: {
    margin: 16,
    paddingVertical: 10,
    alignItems: 'center',
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  loadMoreText: {
    color: '#fff',
    fontWeight: '600',
  },
});