import { useCallback, useRef, useState } from 'react';
import { FlatList, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { listNotes, listNoteTags, NOTE_KINDS } from '../../notesApi';
import type { Note, NoteKind } from '../../notesApi';
import { listProjects } from '../../projectsApi';
import type { Project } from '../../projectsApi';
import { NoteRow } from '../../components/NoteRow';
import { ScreenHeader } from '../../components/ScreenHeader';
import { ScopeFilter, TagFilter, scopeQuery } from '../../components/ListFilters';
import type { Scope } from '../../components/ListFilters';

const PAGE_SIZE = 20;

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

export default function Notes() {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [kind, setKind] = useState<NoteKind | null>(null);
  const [tag, setTag] = useState<string | null>(null);
  const [scope, setScope] = useState<Scope>({ type: 'all' });
  const [notes, setNotes] = useState<Note[]>([]);
  const [total, setTotal] = useState(0);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tags, setTags] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [moreError, setMoreError] = useState<string | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const requestId = useRef(0);

  const baseQuery = useCallback(
    () => ({
      q: search,
      kind: kind ?? undefined,
      tag: tag ?? undefined,
      ...scopeQuery(scope),
    }),
    [search, kind, tag, scope],
  );

  const load = useCallback(async () => {
    const id = ++requestId.current;
    listProjects().then(
      (result) => {
        if (id === requestId.current) setProjects(result);
      },
      () => {},
    );
    listNoteTags().then(
      (result) => {
        if (id === requestId.current) setTags(result);
      },
      () => {},
    );
    try {
      const page = await listNotes({ ...baseQuery(), limit: PAGE_SIZE, offset: 0 });
      if (id !== requestId.current) return;
      setNotes(page.items);
      setTotal(page.total);
      setError(null);
      setMoreError(null);
    } catch (e) {
      if (id !== requestId.current) return;
      setError(messageOf(e));
    } finally {
      if (id === requestId.current) setLoaded(true);
    }
  }, [baseQuery]);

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
      const page = await listNotes({ ...baseQuery(), limit: PAGE_SIZE, offset: notes.length });
      if (id !== requestId.current) return;
      setNotes((current) => [...current, ...page.items]);
      setTotal(page.total);
      setMoreError(null);
    } catch (e) {
      if (id !== requestId.current) return;
      setMoreError(messageOf(e));
    }
  }, [baseQuery, notes.length]);

  const filtered = search.trim().length > 0 || kind !== null || tag !== null || scope.type !== 'all';

  const header = (
    <View>
      <ScreenHeader title="Notes" />
      <TextInput
        style={styles.search}
        placeholder="Search notes"
        accessibilityLabel="Search notes"
        value={search}
        onChangeText={setSearch}
        autoCapitalize="none"
        autoCorrect={false}
      />
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.kindRow}
        accessibilityRole="radiogroup"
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
        {NOTE_KINDS.map((option) => (
          <Pressable
            key={option}
            accessibilityRole="radio"
            accessibilityLabel={`Kind: ${option}`}
            accessibilityState={{ selected: kind === option }}
            onPress={() => setKind(option)}
            style={[styles.chip, kind === option && styles.chipSelected]}
          >
            <Text style={[styles.chipText, kind === option && styles.chipTextSelected]}>{option}</Text>
          </Pressable>
        ))}
      </ScrollView>
      <TagFilter tags={tags} value={tag} onChange={setTag} />
      <ScopeFilter projects={projects} value={scope} onChange={setScope} />
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Add note"
        onPress={() => router.push('/note/new')}
        style={styles.addButton}
      >
        <Text style={styles.addText}>Add note</Text>
      </Pressable>
      <Text style={styles.total}>{`Notes: ${total}`}</Text>
      {error !== null ? <Text style={styles.error}>{error}</Text> : null}
    </View>
  );

  const footer = (
    <View>
      {notes.length < total ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Load more"
          onPress={() => void loadMore()}
          style={styles.addButton}
        >
          <Text style={styles.addText}>Load more</Text>
        </Pressable>
      ) : null}
      {moreError !== null ? <Text style={styles.error}>{moreError}</Text> : null}
      {loaded && notes.length === 0 && error === null ? (
        <Text style={styles.empty}>{filtered ? 'Nothing matches.' : 'No notes yet.'}</Text>
      ) : null}
    </View>
  );

  return (
    <SafeAreaView style={styles.screen} edges={['top']}>
      {header}
      <FlatList
        testID="note-list"
        data={notes}
        keyExtractor={(note) => String(note.id)}
        renderItem={({ item }) => (
          <NoteRow note={item} onOpen={() => router.push(`/note/${item.id}`)} />
        )}
        ListFooterComponent={footer}
        refreshing={refreshing}
        onRefresh={() => void onRefresh()}
        keyboardShouldPersistTaps="handled"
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
    paddingVertical: 8,
    borderWidth: 1,
    borderColor: '#c4c4c4',
    borderRadius: 8,
    fontSize: 16,
  },
  kindRow: {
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
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 8,
    backgroundColor: '#2563eb',
  },
  addText: {
    color: '#ffffff',
    fontSize: 15,
    fontWeight: '600',
  },
  total: {
    marginHorizontal: 16,
    marginBottom: 8,
    fontSize: 14,
    color: '#555',
  },
  error: {
    marginHorizontal: 16,
    marginVertical: 8,
    color: '#b00020',
    fontSize: 14,
  },
  empty: {
    margin: 16,
    fontSize: 15,
    color: '#555',
  },
});