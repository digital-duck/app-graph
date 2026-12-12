import { useCallback, useMemo, useRef, useState } from 'react';
import {
  FlatList,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import type { Href } from 'expo-router';
import { listNotes, listNoteTags, NOTE_KINDS } from '../../notesApi';
import type { Note, NoteKind, NoteQuery } from '../../notesApi';
import { listProjects } from '../../projectsApi';
import type { Project } from '../../projectsApi';
import { today } from '../../labels';
import { NoteRow } from '../../components/NoteRow';
import { ScreenHeader } from '../../components/ScreenHeader';

const PAGE_SIZE = 20;

type Scope =
  | { type: 'all' }
  | { type: 'personal' }
  | { type: 'project'; id: number };

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function isSameScope(a: Scope, b: Scope): boolean {
  if (a.type !== b.type) return false;
  if (a.type === 'project' && b.type === 'project') return a.id === b.id;
  return true;
}

function Choice(props: {
  label: string;
  text: string;
  selected: boolean;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityLabel={props.label}
      accessibilityState={{ selected: props.selected }}
      onPress={props.onPress}
      style={[styles.choice, props.selected && styles.choiceSelected]}
    >
      <Text style={props.selected ? styles.choiceTextSelected : styles.choiceText}>
        {props.text}
      </Text>
    </Pressable>
  );
}

export default function Notes() {
  const router = useRouter();
  const [search, setSearch] = useState('');
  const [kind, setKind] = useState<NoteKind | null>(null);
  const [tag, setTag] = useState<string | null>(null);
  const [scope, setScope] = useState<Scope>({ type: 'all' });
  const [notes, setNotes] = useState<Note[]>([]);
  const [total, setTotal] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loadMoreError, setLoadMoreError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tags, setTags] = useState<string[]>([]);
  const requestId = useRef(0);

  const query = useMemo<NoteQuery>(() => {
    const result: NoteQuery = { limit: PAGE_SIZE };
    if (search.trim().length > 0) result.q = search;
    if (kind !== null) result.kind = kind;
    if (tag !== null) result.tag = tag;
    if (scope.type === 'personal') result.personal = true;
    if (scope.type === 'project') result.project_id = scope.id;
    return result;
  }, [search, kind, tag, scope]);

  const loadNotes = useCallback(async () => {
    requestId.current += 1;
    const id = requestId.current;
    try {
      const page = await listNotes({ ...query, limit: PAGE_SIZE, offset: 0 });
      if (id !== requestId.current) return;
      setNotes(page.items);
      setTotal(page.total);
      setError(null);
      setLoadMoreError(null);
    } catch (failure) {
      if (id !== requestId.current) return;
      setError(messageOf(failure));
    } finally {
      if (id === requestId.current) setLoaded(true);
    }
  }, [query]);

  const loadChoices = useCallback(async () => {
    const [projectResult, tagResult] = await Promise.allSettled([
      listProjects(),
      listNoteTags(),
    ]);
    if (projectResult.status === 'fulfilled') setProjects(projectResult.value);
    if (tagResult.status === 'fulfilled') setTags(tagResult.value);
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadNotes();
      void loadChoices();
    }, [loadNotes, loadChoices]),
  );

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await Promise.all([loadNotes(), loadChoices()]);
    setRefreshing(false);
  }, [loadNotes, loadChoices]);

  const loadMore = useCallback(async () => {
    const id = requestId.current;
    try {
      const page = await listNotes({ ...query, limit: PAGE_SIZE, offset: notes.length });
      if (id !== requestId.current) return;
      setNotes((current) => [...current, ...page.items]);
      setTotal(page.total);
      setLoadMoreError(null);
    } catch (failure) {
      if (id !== requestId.current) return;
      setLoadMoreError(messageOf(failure));
    }
  }, [query, notes.length]);

  const filtered =
    search.trim().length > 0 || kind !== null || tag !== null || scope.type !== 'all';

  const header = (
    <View>
      <ScreenHeader title="Notes" />
      <View style={styles.section}>
        <Text style={styles.total}>{`Today: ${today()}`}</Text>
        <TextInput
          style={styles.input}
          placeholder="Search notes"
          accessibilityLabel="Search notes"
          value={search}
          onChangeText={setSearch}
          autoCapitalize="none"
          autoCorrect={false}
        />
        <View style={styles.choices}>
          <Choice
            label="Kind: all"
            text="All kinds"
            selected={kind === null}
            onPress={() => setKind(null)}
          />
          {NOTE_KINDS.map((item) => (
            <Choice
              key={item}
              label={`Kind: ${item}`}
              text={item}
              selected={kind === item}
              onPress={() => setKind(item)}
            />
          ))}
        </View>
        {tags.length > 0 ? (
          <View style={styles.choices}>
            <Choice
              label="Tag: all"
              text="All tags"
              selected={tag === null}
              onPress={() => setTag(null)}
            />
            {tags.map((item) => (
              <Choice
                key={item}
                label={`Tag: ${item}`}
                text={item}
                selected={tag === item}
                onPress={() => setTag(item)}
              />
            ))}
          </View>
        ) : null}
        <View style={styles.choices}>
          <Choice
            label="Scope: All"
            text="All"
            selected={isSameScope(scope, { type: 'all' })}
            onPress={() => setScope({ type: 'all' })}
          />
          <Choice
            label="Scope: Personal"
            text="Personal"
            selected={isSameScope(scope, { type: 'personal' })}
            onPress={() => setScope({ type: 'personal' })}
          />
          {projects.map((project) => (
            <Choice
              key={project.id}
              label={`Scope: ${project.name}`}
              text={project.name}
              selected={isSameScope(scope, { type: 'project', id: project.id })}
              onPress={() => setScope({ type: 'project', id: project.id })}
            />
          ))}
        </View>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Add note"
          onPress={() => router.push('/note/new' as Href)}
          style={styles.addButton}
        >
          <Text style={styles.addButtonText}>Add note</Text>
        </Pressable>
        <Text style={styles.total}>{`Notes: ${total}`}</Text>
        {error !== null ? <Text style={styles.error}>{error}</Text> : null}
      </View>
    </View>
  );

  const footer = (
    <View style={styles.section}>
      {notes.length < total ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Load more"
          onPress={() => {
            void loadMore();
          }}
          style={styles.addButton}
        >
          <Text style={styles.addButtonText}>Load more</Text>
        </Pressable>
      ) : null}
      {loadMoreError !== null ? <Text style={styles.error}>{loadMoreError}</Text> : null}
      {loaded && notes.length === 0 && error === null ? (
        <Text style={styles.empty}>{filtered ? 'Nothing matches.' : 'No notes yet.'}</Text>
      ) : null}
    </View>
  );

  return (
    <View style={styles.container}>
      {header}
      <FlatList
        testID="note-list"
        data={notes}
        keyExtractor={(note) => String(note.id)}
        renderItem={({ item }) => (
          <NoteRow note={item} onOpen={() => router.push(`/note/${item.id}` as Href)} />
        )}
        ListFooterComponent={footer}
        refreshing={refreshing}
        onRefresh={() => {
          void onRefresh();
        }}
        keyboardShouldPersistTaps="handled"
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  section: {
    paddingHorizontal: 16,
    paddingBottom: 8,
  },
  input: {
    borderWidth: 1,
    borderColor: '#bbb',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 16,
    marginBottom: 8,
  },
  choices: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 8,
  },
  choice: {
    borderWidth: 1,
    borderColor: '#0a58ca',
    borderRadius: 16,
    paddingHorizontal: 12,
    paddingVertical: 6,
    marginRight: 6,
    marginBottom: 6,
  },
  choiceSelected: {
    backgroundColor: '#0a58ca',
  },
  choiceText: {
    color: '#0a58ca',
  },
  choiceTextSelected: {
    color: '#fff',
  },
  addButton: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 8,
    marginVertical: 4,
  },
  addButtonText: {
    fontSize: 16,
    color: '#0a58ca',
  },
  total: {
    fontSize: 14,
    color: '#555',
    marginTop: 4,
  },
  error: {
    color: '#b00020',
    marginTop: 8,
  },
  empty: {
    textAlign: 'center',
    color: '#555',
    marginTop: 16,
  },
});