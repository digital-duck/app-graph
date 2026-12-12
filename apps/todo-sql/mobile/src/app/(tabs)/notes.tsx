import { useCallback, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { listNotes, listNoteTags, NOTE_KINDS } from '../../notesApi';
import type { Note, NoteKind, NoteQuery } from '../../notesApi';
import { NoteRow } from '../../components/NoteRow';
import { ScreenHeader } from '../../components/ScreenHeader';
import { SearchBox } from '../../components/SearchBox';
import { TagFilter } from '../../components/ListFilters';

const PAGE_SIZE = 20;

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function Notes() {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [kind, setKind] = useState<NoteKind | null>(null);
  const [tag, setTag] = useState<string | null>(null);
  const [tags, setTags] = useState<string[]>([]);
  const [notes, setNotes] = useState<Note[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const latestRequest = useRef(0);

  const buildQuery = useCallback(
    (offset: number): NoteQuery => {
      const query: NoteQuery = { limit: PAGE_SIZE, offset };
      if (search.length > 0) query.q = search;
      if (kind !== null) query.kind = kind;
      if (tag !== null) query.tag = tag;
      return query;
    },
    [search, kind, tag],
  );

  const loadFirstPage = useCallback(() => {
    const requestId = ++latestRequest.current;
    listNoteTags().then(
      (next) => {
        if (requestId === latestRequest.current) setTags(next);
      },
      () => undefined,
    );
    return listNotes(buildQuery(0)).then(
      (page) => {
        if (requestId !== latestRequest.current) return;
        setNotes(page.items);
        setTotal(page.total);
        setError(null);
      },
      (failure: unknown) => {
        if (requestId !== latestRequest.current) return;
        setError(errorMessage(failure));
      },
    );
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
    const requestId = latestRequest.current;
    setLoadingMore(true);
    try {
      const page = await listNotes(buildQuery(notes.length));
      if (requestId !== latestRequest.current) return;
      setNotes((current) => [...current, ...page.items]);
      setTotal(page.total);
      setError(null);
    } catch (failure) {
      if (requestId === latestRequest.current) setError(errorMessage(failure));
    } finally {
      setLoadingMore(false);
    }
  }, [buildQuery, notes.length]);

  const filtered = search.trim().length > 0 || kind !== null || tag !== null;

  return (
    <SafeAreaView style={styles.screen}>
      <ScreenHeader
        title="Notes"
        addLabel="Add note"
        onAdd={() => router.push('/note/new')}
      />
      <View style={styles.controls}>
        <SearchBox value={search} onChangeText={setSearch} placeholder="Search notes" />
        <View style={styles.kinds} accessibilityRole="radiogroup">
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
          {NOTE_KINDS.map((option) => (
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
        <Text style={styles.count}>{`Notes: ${total}`}</Text>
        {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      </View>
      <FlatList
        testID="note-list"
        data={notes}
        keyExtractor={(note) => String(note.id)}
        renderItem={({ item }) => (
          <NoteRow note={item} onOpen={() => router.push(`/note/${item.id}`)} />
        )}
        refreshing={refreshing}
        onRefresh={onRefresh}
        ListEmptyComponent={
          error === null ? (
            <Text style={styles.empty}>{filtered ? 'Nothing matches.' : 'No notes yet.'}</Text>
          ) : undefined
        }
        ListFooterComponent={
          notes.length < total ? (
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Load more"
              disabled={loadingMore}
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
  controls: {
    paddingHorizontal: 12,
    gap: 6,
  },
  kinds: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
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
  count: {
    fontSize: 13,
    color: '#6b7280',
  },
  error: {
    color: '#b91c1c',
    fontSize: 14,
  },
  empty: {
    padding: 16,
    textAlign: 'center',
    color: '#6b7280',
  },
  loadMore: {
    margin: 12,
    paddingVertical: 10,
    alignItems: 'center',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  loadMoreText: {
    color: '#2563eb',
    fontWeight: '600',
  },
});