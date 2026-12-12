import { Stack } from 'expo-router';
import { AuthProvider, useAuth } from '../auth';

function RootStack() {
  const { status } = useAuth();

  if (status === 'loading') return null;

  const signedIn = status === 'signedIn';

  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Protected guard={signedIn}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="task/[id]" />
        <Stack.Screen name="project/[id]" />
        <Stack.Screen name="project/new" />
        <Stack.Screen name="project/[id]/tasks" />
        <Stack.Screen name="project/[id]/task/[taskId]" />
        <Stack.Screen name="project/[id]/task/new" />
        <Stack.Screen name="note/[id]" />
        <Stack.Screen name="note/new" />
      </Stack.Protected>
      <Stack.Protected guard={!signedIn}>
        <Stack.Screen name="sign-in" />
      </Stack.Protected>
    </Stack>
  );
}

export default function RootLayout() {
  return (
    <AuthProvider>
      <RootStack />
    </AuthProvider>
  );
}