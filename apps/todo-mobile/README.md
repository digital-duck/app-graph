# Todo Mobile

An Android todo app (React Native, Expo SDK 58) backed by the FastAPI + SQLite backend of [`apps/todo`](../todo/README.md).
The app is hand-written; there is no blueprint for it yet.

## Run it on a Samsung phone

1. Install **Expo Go** from the Play Store. It must support SDK 58; if it doesn't, install this APK on the phone:
   <https://github.com/expo/expo-go-releases/releases/download/Expo-Go-58.0.6/Expo-Go-58.0.6.apk>
2. Put the phone on the same Wi-Fi network as this computer.
3. Terminal 1, the backend (from this folder):

   ```bash
   pip install -r ../todo/backend/requirements.txt
   uvicorn serve:app --host 0.0.0.0 --port 8000
   ```

4. Terminal 2, the app:

   ```bash
   cd mobile
   npm install
   npx expo start
   ```

5. Scan the QR code with Expo Go.

The backend has no login: anyone on your network can read and change the todos while it runs. Use a trusted network and
stop it when you're done.

## Browser preview (no phone)

Start the backend as above (`--host 127.0.0.1` is enough), then `cd mobile && npx expo start --web` and open
<http://localhost:8081>.

## Pointing the app at another backend

- **App side:** `EXPO_PUBLIC_API_URL` sets the backend URL (default `http://<dev computer>:8000`). Either prefix the command
  or copy `mobile/.env.example` to `mobile/.env`, then restart Expo. For a cloud deployment use its `https://` URL.
- **`serve.py` side (local only):** `TODO_BACKEND_DIR=todo-sql/backend uvicorn serve:app ...` serves another app's backend;
  `CORS_ORIGINS=http://localhost:8081,https://...` sets the allowed browser origins. A deployed backend needs no `serve.py`,
  just its own CORS settings if you use the browser preview.
- The app calls `GET/POST /todos` and `PUT/DELETE /todos/{id}` with no login. A backend with a different API
  (`todo-sql` has projects, tasks and tokens) needs `mobile/src/api.ts` and the screen changed first.

## Tests

```bash
cd mobile
npm test        # Jest: the API client and the screen, with the network mocked
npm run build   # type check
```

## If the app can't reach the server

The red message shows the address the app tried. Open `http://<that address>:8000/todos` in the phone's browser.

- No response: check the Wi-Fi network and this computer's firewall (ports 8000 and 8081).
- Wrong address (this computer has more than one): `EXPO_PUBLIC_API_URL=http://<ip>:8000 npx expo start`

## Layout

| Path | What it is |
|---|---|
| `mobile/App.tsx` | The screen: list, add, check off, delete, pull to refresh |
| `mobile/src/api.ts` | Calls to the backend |
| `mobile/tests/` | The app's tests |
| `serve.py` | Starts the `apps/todo` backend with the browser preview allowed |
