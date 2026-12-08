import app from '../app.json';
import pkg from '../package.json';

test('the app starts through Expo Router and has the plugins it needs', () => {
  expect(pkg.main).toBe('expo-router/entry');
  expect(app.expo.plugins).toEqual(expect.arrayContaining(['expo-router', 'expo-secure-store']));
});
