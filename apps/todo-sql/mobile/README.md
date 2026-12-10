# Project Manager (mobile)

An Android app (Expo SDK 58, React Native, TypeScript) on the [`todo-sql`](../README.md) backend. This first slice
signs in and manages the signed-in user's personal tasks. Projects, notes and contacts come in later changes
(see the `app-graph__add-todo-sql-mobile` change in graph-store).

## Run it

1. Install **Expo Go** (it must support SDK 58) and put the phone on the same Wi-Fi network as this computer.
2. Backend, from `apps/todo-sql/backend`. Set a fixed secret, or sign-ins end whenever the server restarts:

   ```bash
   APP_SECRET_KEY=<any long random string> uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

3. The app, from this folder:

   ```bash
   npm install
   npx expo start
   ```

4. Scan the QR code with Expo Go and sign in with an account created on the web app.

## Pointing the app at another backend

`EXPO_PUBLIC_API_URL` sets the server address. In development it defaults to `http://<this computer>:8000`.
Copy `.env.example` to `.env`, or prefix the command (`EXPO_PUBLIC_API_URL=http://192.168.1.20:8000 npx expo start`),
then restart Expo. A **release build refuses `http://`**; use an `https://` address.

## Tests

```bash
npm test        # Jest, network and secure storage mocked
npm run build   # type check
```

## Layout

| Path | What it is |
|---|---|
| `src/app/` | Expo Router routes: `sign-in.tsx`, `index.tsx` (personal tasks), `_layout.tsx` (auth guard) |
| `src/api.ts` | Calls to the backend: bearer token, errors, 401 hook |
| `src/auth.tsx` | Signed-in state: restore, sign in, sign out |
| `src/storage.ts` | The token in secure storage |
| `tests/` | Jest tests, network and secure storage mocked |
| `../blueprint/mobile/app.graph.yaml` | The component's blueprint, checked against the backend's contracts |
