import { Tabs } from 'expo-router';

export default function TabsLayout() {
  return (
    <Tabs screenOptions={{ headerShown: false }}>
      <Tabs.Screen
        name="index"
        options={{ title: 'Tasks', tabBarAccessibilityLabel: 'Tasks tab' }}
      />
      <Tabs.Screen
        name="projects"
        options={{ title: 'Projects', tabBarAccessibilityLabel: 'Projects tab' }}
      />
      <Tabs.Screen
        name="notes"
        options={{ title: 'Notes', tabBarAccessibilityLabel: 'Notes tab' }}
      />
      <Tabs.Screen
        name="contacts"
        options={{ title: 'Contacts', tabBarAccessibilityLabel: 'Contacts tab' }}
      />
    </Tabs>
  );
}