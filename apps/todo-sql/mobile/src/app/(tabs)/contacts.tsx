import { useCallback, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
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
import { ContactRow } from '../../components/ContactRow';
import { TagFilter } from '../../components/ListFilters';
import { ScreenHeader } from '../../components/ScreenHeader';
import SearchBox from '../../components/SearchBox';

const PAGE_SIZE = 20;

export default function Contacts() {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [kind, setKind] = useState<ContactKind | null>(null);
  const [tag, setTag] = useState<string | null>(null);
  const [tags, setTags] = useState<string[]>([]);
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const latestRequest = useRef(0);

  const buildQuery = useCallback(
    (offset: number): ContactQuery => {
      const query: ContactQuery = { limit: PAGE_SIZE, offset };
      if (search.trim().length > 0) query.q = search;
      if (kind !== null) query.kind = kind;
      if (tag !== null) query.tag = tag;
      return query;
    },
    [search, kind, tag],
  );

  const load = useCallback(async () => {
    latestRequest.current += 1;
    const requestId = latestRequest.current;

    listContactTags()
      .then((next) => {
        if (requestId === latestRequest.current) setTags(next);
      })
      .catch(() => undefined);

    try {
      const page = await listContacts(buildQuery(0));
      if (requestId !== latestRequest.current) return;
      setContacts(page.items);
      setTotal(page.total);
      setError(null);
    } catch (e) {
      if (requestId !== latestRequest.current) return;
      setError(e instanceof Error ? e.message : String(e));
    }
  }, [buildQuery]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await load();
    } finally {
      setRefreshing(false);
    }
  }, [load]);

  const loadMore = useCallback(async () => {
    const requestId = latestRequest.current;
    try {
      const page = await listContacts(buildQuery(contacts.length));
      if (requestId !== latestRequest.current) return;
      setContacts((current) => [...current, ...page.items]);
      setTotal(page.total);
      setError(null);
    } catch (e) {
      if (requestId !== latestRequest.current) return;
      setError(e instanceof Error ? e.message : String(e));
    }
  }, [buildQuery, contacts.length]);

  const filtersApplied = search.trim().length > 0 || kind !== null || tag !== null;

  const header = (
    <View>
      <View style={styles.searchWrap}>
        <SearchBox value={search} onChangeText={setSearch} placeholder="Search contacts" />
      </View>
      <View style={styles.kindRow} accessibilityRole="radiogroup">
        <Pressable
          accessibilityRole="radio"
          accessibilityLabel="Kind: all"
          accessibilityState={{ selected: kind === null }}
          onPress={() => setKind(null)}
          style={[styles.chip, kind === null && styles.chipSelected]}
        >
          <Text style={[styles.chipText, kind === null && styles.chipTextSelected]}>
            All kinds
          </Text>
        </Pressable>
        {CONTACT_KINDS.map((option) => (
          <Pressable
            key={option}
            accessibilityRole="radio"
            accessibilityLabel={`Kind: ${option}`}
            accessibilityState={{ selected: kind === option }}
            onPress={() => setKind(option)}
            style={[styles.chip, kind === option && styles.chipSelected]}
          >
            <Text style={[styles.chipText, kind === option && styles.chipTextSelected]}>
              {option}
            </Text>
          </Pressable>
        ))}
      </View>
      <TagFilter tags={tags} value={tag} onChange={setTag} />
      <Text style={styles.total}>{`Contacts: ${total}`}</Text>
    </View>
  );

  const footer = (
    <View style={styles.footer}>
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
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
      {contacts.length === 0 && error === null ? (
        <Text style={styles.empty}>{filtersApplied ? 'Nothing matches.' : 'No contacts yet.'}</Text>
      ) : null}
    </View>
  );

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <ScreenHeader
        title="Contacts"
        addLabel="Add contact"
        onAdd={() => router.push('/contact/new')}
      />
      <FlatList
        testID="contact-list"
        data={contacts}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item }) => (
          <ContactRow contact={item} onOpen={() => router.push(`/contact/${item.id}`)} />
        )}
        ListHeaderComponent={header}
        ListFooterComponent={footer}
        refreshing={refreshing}
        onRefresh={() => {
          void onRefresh();
        }}
        keyboardShouldPersistTaps="handled"
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  searchWrap: {
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  kindRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: '#9ca3af',
    backgroundColor: '#ffffff',
  },
  chipSelected: {
    backgroundColor: '#2563eb',
    borderColor: '#2563eb',
  },
  chipText: {
    fontSize: 13,
    color: '#374151',
  },
  chipTextSelected: {
    color: '#ffffff',
  },
  total: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    fontSize: 14,
    color: '#374151',
  },
  footer: {
    paddingVertical: 12,
    paddingHorizontal: 16,
    alignItems: 'center',
  },
  error: {
    color: '#b91c1c',
    marginBottom: 8,
  },
  loadMore: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  loadMoreText: {
    color: '#ffffff',
    fontWeight: '600',
  },
  empty: {
    color: '#6b7280',
    fontSize: 15,
  },
});