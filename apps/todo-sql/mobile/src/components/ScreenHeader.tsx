// src/components/ScreenHeader.tsx
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useAuth } from '../auth';

type ScreenHeaderProps = {
  title: string;
  addLabel?: string;
  onAdd?: () => void;
};

export function ScreenHeader({ title, addLabel, onAdd }: ScreenHeaderProps) {
  const { email, signOut } = useAuth();

  return (
    <View style={styles.row}>
      <Text style={styles.title} accessibilityRole="header" numberOfLines={1}>
        {title}
      </Text>
      {onAdd ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={addLabel}
          onPress={onAdd}
          style={styles.addButton}
        >
          <Text style={styles.addText}>+</Text>
        </Pressable>
      ) : null}
      <View style={styles.account}>
        {email !== null ? (
          <Text style={styles.email} numberOfLines={1}>
            {email}
          </Text>
        ) : null}
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Logoff"
          onPress={() => {
            void signOut();
          }}
          style={styles.logoff}
        >
          <Text style={styles.logoffText}>Logoff</Text>
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  title: {
    flexShrink: 1,
    fontSize: 20,
    fontWeight: '700',
  },
  addButton: {
    width: 28,
    height: 28,
    borderRadius: 14,
    marginLeft: 8,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#2563eb',
  },
  addText: {
    color: '#ffffff',
    fontSize: 18,
    lineHeight: 20,
    fontWeight: '700',
  },
  account: {
    flex: 1,
    marginLeft: 12,
    alignItems: 'flex-end',
  },
  email: {
    fontSize: 11,
    color: '#6b7280',
  },
  logoff: {
    paddingVertical: 2,
  },
  logoffText: {
    fontSize: 13,
    color: '#2563eb',
    fontWeight: '600',
  },
});