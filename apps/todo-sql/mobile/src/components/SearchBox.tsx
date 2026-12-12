import { StyleSheet, Text, TextInput, View } from 'react-native';

type SearchBoxProps = {
  value: string;
  onChangeText: (text: string) => void;
  placeholder: string;
};

export function SearchBox({ value, onChangeText, placeholder }: SearchBoxProps): React.JSX.Element {
  return (
    <View style={styles.row}>
      <TextInput
        style={styles.input}
        value={value}
        onChangeText={onChangeText}
        placeholder={placeholder}
        accessibilityLabel={placeholder}
        autoCapitalize="none"
        autoCorrect={false}
      />
      <Text style={styles.icon} importantForAccessibility="no">
        🔍
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#d9d9d9',
    borderRadius: 10,
    paddingVertical: 4,
    paddingHorizontal: 12,
  },
  input: {
    flex: 1,
    fontSize: 16,
    paddingVertical: 6,
  },
  icon: {
    fontSize: 16,
    marginLeft: 8,
  },
});