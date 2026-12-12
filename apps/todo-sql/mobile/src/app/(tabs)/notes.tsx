import { useCallback, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import {
  NOTE_KINDS,
  listNoteTags,
  listNotes,
  type Note,
  type NoteKind,
  type NoteQuery,
} from '../../notesApi';
import { ApiError } from '../../http';
import { NoteRow } from '../../components/NoteRow';
import { ScreenHeader } from '../../components/ScreenHeader';
import { SearchBox } from '../../components/SearchBox';
import { Dropdown, type DropdownOption } from '../../components/Dropdown';
import { TagFilter } from '../../components/ListFilters';

const PAGE_SIZE = 20;

const KIND_OPTIONS: DropdownOption[] = [
  { value: '', label: 'All' },
  ...NOTE_KINDS.map((kind) => ({ value: kind, label: kind })),
];

function messageOf(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return error instanceof Error ? error.message : String(error);
}

export default function Notes(): React.JSX.Element {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [kind, setKind] = useState('');
  const [tag, setTag] = useState<string | null>(null);
  const [tags, setTags] = useState<string[]>([]);
  const [notes, setNotes] = useState<Note[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const generation = useRef(0);

  const buildQuery = useCallback(
    (offset: number): NoteQuery => {
      const query: NoteQuery = { limit: PAGE_SIZE, offset };
      if (search !== '') query.q = search;
      if (kind !== '') query.kind = kind as NoteKind;
      if (tag !== null) query.tag = tag;
      return query;
    },
    [search, kind, tag],
  );

  const loadFirstPage = useCallback(async () => {
    generation.current += 1;
    const current = generation.current;
    listNoteTags().then(
      (result) => {
        if (current === generation.current) setTags(result);
      },
      () => {},
    );
    try {
      const page = await listNotes(buildQuery(0));
      if (current !== generation.current) return;
      setNotes(page.items);
      setTotal(page.total);
      setError(null);
    } catch (e) {
      if (current !== generation.current) return;
      setError(messageOf(e));
    }
  }, [buildQuery]);

  useFocusEffect(
    useCallback(() => {
      void loadFirstPage();
    }, [loadFirstPage]),
  );

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await loadFirstPage();
    setRefreshing(false);
  }, [loadFirstPage]);

  const loadMore = useCallback(async () => {
    const current = generation.current;
    try {
      const page = await listNotes(buildQuery(notes.length));
      if (current !== generation.current) return;
      setNotes((existing) => [...existing, ...page.items]);
      setTotal(page.total);
      setError(null);
    } catch (e) {
      if (current !== generation.current) return;
      setError(messageOf(e));
    }
  }, [buildQuery, notes.length]);

  const filtered = search.trim() !== '' || kind !== '' || tag !== null;

  return (
    <SafeAreaView style={styles.screen}>
      <ScreenHeader
        title="Notes"
        addLabel="Add note"
        onAdd={() => router.push('/note/new')}
      />
      <View style={styles.filters}>
        <SearchBox value={search} onChangeText={setSearch} placeholder="Search notes" />
        <View style={styles.dropdownRow}>
          <Dropdown label="Type" options={KIND_OPTIONS} value={kind} onChange={setKind} />
          <TagFilter tags={tags} value={tag} onChange={setTag} />
        </View>
      </View>
      <Text style={styles.total}>{`Notes: ${total}`}</Text>
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      {notes.length === 0 && error === null ? (
        <Text style={styles.empty}>{filtered ? 'Nothing matches.' : 'No notes yet.'}</Text>
      ) : null}
      <FlatList
        testID="note-list"
        data={notes}
        keyExtractor={(note) => String(note.id)}
        renderItem={({ item }) => (
          <NoteRow note={item} onOpen={() => router.push(`/note/${item.id}`)} />
        )}
        refreshing={refreshing}
        onRefresh={onRefresh}
        ListFooterComponent={
          notes.length < total ? (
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
    backgroundColor: '#ffffff',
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
    fontSize: 13,
    color: '#555555',
  },
  error: {
    paddingHorizontal: 16,
    paddingBottom: 8,
    color: '#b00020',
  },
  empty: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    color: '#555555',
  },
  loadMore: {
    alignSelf: 'center',
    marginVertical: 12,
    paddingVertical: 8,
    paddingHorizontal: 16,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  loadMoreText: {
    color: '#ffffff',
    fontWeight: '600',
  },
});