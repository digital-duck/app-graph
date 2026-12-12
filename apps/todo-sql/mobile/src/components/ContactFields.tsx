import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import {
  CONTACT_KINDS,
  DETAIL_KINDS,
  type ContactKind,
  type Detail,
} from '../contactsApi';

export type ContactValue = {
  kind: ContactKind;
  name: string;
  organisation: string;
  job_title: string;
  notes: string;
  tags: string;
  details: Detail[];
};

type Props = {
  value: ContactValue;
  onChange: (next: ContactValue) => void;
};

export function ContactFields({ value, onChange }: Props) {
  const setField = <K extends keyof ContactValue>(key: K, fieldValue: ContactValue[K]) => {
    onChange({ ...value, [key]: fieldValue });
  };

  const replaceDetail = (index: number, changes: Partial<Detail>) => {
    setField(
      'details',
      value.details.map((detail, i) => (i === index ? { ...detail, ...changes } : detail)),
    );
  };

  const removeDetail = (index: number) => {
    setField(
      'details',
      value.details.filter((_, i) => i !== index),
    );
  };

  const addDetail = () => {
    setField('details', [...value.details, { kind: 'email', label: '', value: '' }]);
  };

  return (
    <View style={styles.container}>
      <View style={styles.row}>
        {CONTACT_KINDS.map((kind) => {
          const selected = value.kind === kind;
          return (
            <Pressable
              key={kind}
              accessibilityRole="radio"
              accessibilityLabel={`Kind ${kind}`}
              accessibilityState={{ selected }}
              onPress={() => setField('kind', kind)}
              style={[styles.chip, selected && styles.chipSelected]}
            >
              <Text style={selected ? styles.chipTextSelected : styles.chipText}>{kind}</Text>
            </Pressable>
          );
        })}
      </View>

      <TextInput
        style={styles.input}
        placeholder="Name"
        accessibilityLabel="Name"
        value={value.name}
        onChangeText={(text) => setField('name', text)}
      />
      <TextInput
        style={styles.input}
        placeholder="Organisation"
        accessibilityLabel="Organisation"
        value={value.organisation}
        onChangeText={(text) => setField('organisation', text)}
      />
      <TextInput
        style={styles.input}
        placeholder="Job title"
        accessibilityLabel="Job title"
        value={value.job_title}
        onChangeText={(text) => setField('job_title', text)}
      />
      <TextInput
        style={[styles.input, styles.notes]}
        placeholder="Notes"
        accessibilityLabel="Notes"
        multiline
        value={value.notes}
        onChangeText={(text) => setField('notes', text)}
      />
      <TextInput
        style={styles.input}
        placeholder="Tags, separated by commas"
        accessibilityLabel="Tags"
        value={value.tags}
        onChangeText={(text) => setField('tags', text)}
      />

      {value.details.map((detail, index) => {
        const n = index + 1;
        return (
          <View key={index} style={styles.detail}>
            <View style={styles.row}>
              {DETAIL_KINDS.map((kind) => {
                const selected = detail.kind === kind;
                return (
                  <Pressable
                    key={kind}
                    accessibilityRole="radio"
                    accessibilityLabel={`Detail ${n} kind ${kind}`}
                    accessibilityState={{ selected }}
                    onPress={() => replaceDetail(index, { kind })}
                    style={[styles.chip, selected && styles.chipSelected]}
                  >
                    <Text style={selected ? styles.chipTextSelected : styles.chipText}>{kind}</Text>
                  </Pressable>
                );
              })}
            </View>
            <TextInput
              style={styles.input}
              placeholder="Label"
              accessibilityLabel={`Detail ${n} label`}
              value={detail.label}
              onChangeText={(text) => replaceDetail(index, { label: text })}
            />
            <TextInput
              style={styles.input}
              placeholder="Value"
              accessibilityLabel={`Detail ${n} value`}
              autoCapitalize="none"
              value={detail.value}
              onChangeText={(text) => replaceDetail(index, { value: text })}
            />
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={`Remove detail ${n}`}
              onPress={() => removeDetail(index)}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Remove</Text>
            </Pressable>
          </View>
        );
      })}

      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Add detail"
        onPress={addDetail}
        style={styles.button}
      >
        <Text style={styles.buttonText}>Add detail</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 12 },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#999',
  },
  chipSelected: { backgroundColor: '#2563eb', borderColor: '#2563eb' },
  chipText: { color: '#333' },
  chipTextSelected: { color: '#fff' },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 16,
  },
  notes: { minHeight: 80, textAlignVertical: 'top' },
  detail: { gap: 8, padding: 8, borderWidth: 1, borderColor: '#ddd', borderRadius: 8 },
  button: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#2563eb',
  },
  buttonText: { color: '#2563eb' },
});