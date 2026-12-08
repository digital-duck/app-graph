# Tasks

## 1. Project shell

- [x] 1.1 Create `apps/todo-sql/mobile/` from the `todo-mobile/mobile` setup (Expo SDK 58, TypeScript, Jest) with `expo-router` and `expo-secure-store`; verify `npm install`, `npm run build` (type check) and `npm test` pass on the empty shell
- [x] 1.2 Add `.env.example` with `EXPO_PUBLIC_API_URL` and a README for the app (run, tests, how to point at another backend); verify the documented commands run as written

## 2. API client and token storage

- [x] 2.1 Implement the secure-storage module with an in-memory copy and a test replacement; verify tests cover save, load, clear
- [x] 2.2 Implement the API client (base URL, bearer header, typed errors, `onUnauthorized`, HTTPS rule for release builds); verify Jest tests cover header, 401 hook, error text with the address tried, and the release-plus-HTTP refusal
- [x] 2.3 Implement `login`, `listPersonalTasks`, `createPersonalTask`, `setStatus`, `deletePersonalTask`; verify tests assert each URL, method and body against the server's schemas

## 3. Sign-in and auth guard

- [x] 3.1 Build the auth state (restore token at start, sign in, sign out, 401 handling) and the Expo Router guard; verify tests: restart with a token lands on tasks, no token lands on sign-in, 401 returns to sign-in with the session-ended message
- [x] 3.2 Build the sign-in screen with the missing-input, wrong-credentials and unreachable-server messages; verify screen tests for each scenario in `mobile-auth`

## 4. Personal tasks screen

- [x] 4.1 Build the list (unfinished first, empty state, pull to refresh, personal tasks only); verify screen tests with the network mocked
- [x] 4.2 Add, finish/reopen and delete with confirmation, and the failed-action and 404 behavior; verify screen tests for every scenario in `mobile-personal-tasks`
- [x] 4.3 Add the Sign out control; verify the token is removed and the sign-in screen shows

## 5. Blueprint and integration

- [x] 5.1 Add the `mobile` component (`react_native_expo`, imports the backend, lists the routes it calls) to `apps/todo-sql/blueprint/main.graph.yaml`; verify `appgraph validate apps/todo-sql/blueprint` passes
- [ ] 5.2 Run the real backend (`uvicorn` with `APP_SECRET_KEY` set) and the app on a phone or emulator: sign in, add, finish, delete, sign out, and wait or force a 401; verify each behaves as the specs say
- [x] 5.3 Update `docs/DEV/readme-todo-sql.md` phase 10 to "slice 1 done" with the lessons; verify the roadmap table and section 2.8 agree

## Workflow follow-up

- Archive the change after the review requirements are satisfied.
- Open the next change for the Projects tab.
