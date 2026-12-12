# Project Manager (mobile)

An Android app (Expo SDK 58, React Native, TypeScript) on the [`todo-sql`](../README.md) backend. This first slice
signs in and manages the signed-in user's personal tasks. Projects, notes and contacts come in later changes
(see the `app-graph__add-todo-sql-mobile` change in graph-store).

## Run it on a Samsung phone

You need three things running or ready: a backend with an account in it, the Expo dev server, and the phone.
If you have never used Expo Go, read "How it works" in [`../../todo-mobile/README.md`](../../todo-mobile/README.md) first.

### 1. Prepare the phone

1. Install **Expo Go** from the Play Store. It must support SDK 58; if it doesn't, install
   <https://github.com/expo/expo-go-releases/releases/download/Expo-Go-58.0.6/Expo-Go-58.0.6.apk>.
   You don't need an Expo account.
2. Put the phone on the same Wi-Fi network as this computer.

### 2. Start the backend (terminal 1)

Free port 8000 first (stop any other backend, such as `todo-mobile`'s `serve.py`). Then:

```bash
cd apps/todo-sql/backend
pip install -r requirements.txt            # first time only
APP_SECRET_KEY=$GRAPH_APP_SECRET_KEY uvicorn app.main:app --host 0.0.0.0 --port 8000
```
**Note**:
- use `graf util clean-port 8000` if taken
- use `$(openssl rand -hex 24)` to generate secure key

- Use the same `APP_SECRET_KEY` every time. With a new value (or none), every stored sign-in stops working.
- `--host 0.0.0.0` lets the phone reach the backend. Stop it when you're done; it is open to your network.
- The first start upgrades `backend/todos.db`; back it up first if it holds data you care about.

### 3. Make sure you have an account

The app has no sign-up screen; it signs in with an account made in the web app.

- **Database already has accounts:** use one of them.
- **Empty database:** the first account created is the administrator. Create it with the web app
  (`cd apps/todo-sql/frontend && npm install && npm run dev`, open <http://localhost:5173>), or with one call:

```bash
curl -s -X POST http://localhost:8000/auth/register -H 'Content-Type: application/json' \
      -d '{"email": "you@example.com", "password": "<8 to 72 characters>"}'
```

  The call only works while the database has no accounts. After that, the admin adds accounts on the web app.
- More accounts: the admin adds them on the web app's **Users** page.

### 4. Start the app (terminal 2)

```bash
cd apps/todo-sql/mobile
npm install                                # first time only
npx expo start
```

Open Expo Go, choose **Scan QR code**, and scan the code in terminal 2. The first load takes a few seconds while the
bundle downloads. Keep both terminals running while you test (terminal 2 is needed again each time you reopen the app).

### 5. Test, in order

| # | Do | Expect |
|---|---|---|
| 1 | Sign in with a wrong password | "Wrong email or password" |
| 2 | Sign in with the right one | The "My tasks" screen |
| 3 | Add a task | It appears in the list |
| 4 | Tick it, then untick it | It is marked done, then open again |
| 5 | Delete it | It asks first; after you confirm, it goes |
| 6 | Pull down on the list | It refreshes |
| 7 | Sign out, force-close Expo Go, reopen the project | The sign-in screen |
| 8 | Sign in again, stop the backend and restart it with a *different* `APP_SECRET_KEY`, tap a task | "Your session ended" and back to sign-in |

Tasks you add should also appear in the web app under the same account.

### If something goes wrong

- **Red message "Network request failed" or a timeout:** the message shows the address the app tried. Open
  `http://<that address>:8000/docs` in the phone's browser. No page means Wi-Fi or the firewall (ports 8000 and 8081).
- **"Failed to connect to /<ip>:8000" while the web app works on the computer:** the backend is listening on
  `127.0.0.1` only (started without `--host 0.0.0.0`, e.g. for the web app). Stop it and restart with `--host 0.0.0.0`.
  `ss -ltn | grep 8000` should show `0.0.0.0:8000`, not `127.0.0.1:8000`.
- **Wrong address (the computer has several network interfaces):**
  `EXPO_PUBLIC_API_URL=http://<computer ip>:8000 npx expo start`.
- **"Could not connect to development server" when reopening:** terminal 2 isn't running.
- **Signed out unexpectedly:** the backend restarted with a different `APP_SECRET_KEY`, or the 24-hour token expired.
- Send me the step number, what you saw, and the last lines of terminal 1.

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
