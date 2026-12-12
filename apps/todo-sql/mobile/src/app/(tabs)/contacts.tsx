import { useCallback, useRef, useState } from 'react';
import {
  FlatList,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import {
  CONTACT_KINDS,
  listContactTags,
  listContacts,
  type Contact,
  type ContactKind,
  type ContactQuery,
} from '../../contactsApi';
import { listProjects, type Project } from '../../projectsApi';
import { ContactRow } from '../../components/ContactRow';
import { ScreenHeader } from '../../components/ScreenHeader';
import { ScopeFilter, TagFilter, scopeQuery, type Scope } from '../../components/ListFilters';

const PAGE_SIZE = 20;

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function Contacts() {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [kind, setKind] = useState<ContactKind | null>(null);
  const [tag, setTag] = useState<string | null>(null);
  const [scope, setScope] = useState<Scope>({ type: 'all' });
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [total, setTotal] = useState(0);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tags, setTags] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loadMoreError, setLoadMoreError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const requestId = useRef(0);

  const buildQuery = useCallback(
    (offset: number): ContactQuery => {
      const query: ContactQuery = { ...scopeQuery(scope), limit: PAGE_SIZE, offset };
      if (search) query.q = search;
      if (kind) query.kind = kind;
      if (tag !== null) query.tag = tag;
      return query;
    },
    [search, kind, tag, scope],
  );

  const load = useCallback(async () => {
    const id = ++requestId.current;
    listProjects()
      .then((result) => {
        if (id === requestId.current) setProjects(result);
      })
      .catch(() => {});
    listContactTags()
      .then((result) => {
        if (id === requestId.current) setTags(result);
      })
      .catch(() => {});
    try {
      const page = await listContacts(buildQuery(0));
      if (id !== requestId.current) return;
      setContacts(page.items);
      setTotal(page.total);
      setError(null);
      setLoadMoreError(null);
    } catch (e) {
      if (id !== requestId.current) return;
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
      setLoadMoreError(null);
    } catch (e) {
      if (id !== requestId.current) return;
      setLoadMoreError(messageOf(e));
    }
  }, [buildQuery, contacts.length]);

  const filtered =
    search.trim().length > 0 || kind !== null || tag !== null || scope.type !== 'all';

  return (
    <SafeAreaView style={styles.screen}>
      <ScreenHeader title="Contacts" />
      <TextInput
        style={styles.search}
        placeholder="Search contacts"
        accessibilityLabel="Search contacts"
        value={search}
        onChangeText={setSearch}
        autoCapitalize="none"
        autoCorrect={false}
      />
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.chips}
        accessibilityRole="radiogroup"
        style={styles.chipScroll}
      >
        <Pressable
          accessibilityRole="radio"
          accessibilityLabel="Kind: all"
          accessibilityState={{ selected: kind === null }}
          onPress={() => setKind(null)}
          style={[styles.chip, kind === null && styles.chipSelected]}
        >
          <Text style={[styles.chipText, kind === null && styles.chipTextSelected]}>All kinds</Text>
        </Pressable>
        {CONTACT_KINDS.map((item) => (
          <Pressable
            key={item}
            accessibilityRole="radio"
            accessibilityLabel={`Kind: ${item}`}
            accessibilityState={{ selected: kind === item }}
            onPress={() => setKind(item)}
            style={[styles.chip, kind === item && styles.chipSelected]}
          >
            <Text style={[styles.chipText, kind === item && styles.chipTextSelected]}>{item}</Text>
          </Pressable>
        ))}
      </ScrollView>
      <TagFilter tags={tags} value={tag} onChange={setTag} />
      <ScopeFilter projects={projects} value={scope} onChange={setScope} />
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Add contact"
        onPress={() => router.push('/contact/new')}
        style={styles.addButton}
      >
        <Text style={styles.addButtonText}>Add contact</Text>
      </Pressable>
      <Text style={styles.total}>{`Contacts: ${total}`}</Text>
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      <FlatList
        testID="contact-list"
        data={contacts}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item }) => (
          <ContactRow contact={item} onOpen={() => router.push(`/contact/${item.id}`)} />
        )}
        refreshing={refreshing}
        onRefresh={onRefresh}
        ListEmptyComponent={
          error === null ? (
            <Text style={styles.empty}>{filtered ? 'Nothing matches.' : 'No contacts yet.'}</Text>
          ) : undefined
        }
        ListFooterComponent={
          <View>
            {loadMoreError !== null ? <Text style={styles.error}>{loadMoreError}</Text> : null}
            {contacts.length < total ? (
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
            ) : null}
          </View>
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
  search: {
    marginHorizontal: 16,
    marginBottom: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderWidth: 1,
    borderColor: '#c4c4c4',
    borderRadius: 8,
    fontSize: 16,
  },
  chipScroll: {
    flexGrow: 0,
  },
  chips: {
    flexDirection: 'row',
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  chip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#c4c4c4',
    backgroundColor: '#ffffff',
  },
  chipSelected: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  chipText: {
    fontSize: 14,
    color: '#333333',
  },
  chipTextSelected: {
    color: '#ffffff',
  },
  addButton: {
    alignSelf: 'flex-start',
    marginHorizontal: 16,
    marginVertical: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  addButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
  total: {
    paddingHorizontal: 16,
    paddingBottom: 6,
    fontSize: 14,
    color: '#555',
  },
  error: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    color: '#b00020',
  },
  empty: {
    padding: 16,
    textAlign: 'center',
    color: '#555',
  },
  loadMore: {
    alignItems: 'center',
    padding: 14,
  },
  loadMoreText: {
    fontSize: 16,
    color: '#0a58ca',
  },
});