import { StyleSheet, Text, TextInput, View } from 'react-native';

type SearchBoxProps = {
  value: string;
  onChangeText: (text: string) => void;
  placeholder: string;
};

export function SearchBox({ value, onChangeText, placeholder }: SearchBoxProps) {
  return (
    <View style={styles.row}>
      <Text style={styles.icon} importantForAccessibility="no">
        🔍
      </Text>
      <TextInput
        style={styles.input}
        placeholder={placeholder}
        accessibilityLabel={placeholder}
        value={value}
        onChangeText={onChangeText}
        autoCapitalize="none"
        autoCorrect={false}
      />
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
    paddingHorizontal: 10,
  },
  icon: {
    marginRight: 8,
    fontSize: 16,
  },
  input: {
    flex: 1,
    fontSize: 16,
    paddingVertical: 6,
  },
});

export default SearchBox;