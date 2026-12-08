# Proposal

## Why

todo-sql has a web frontend only. Phase 10 of its roadmap is an Android app, and the old `apps/todo-mobile/` cannot
be ported: it has no sign-in and talks to the older `apps/todo` API. A thin first slice proves the whole path, from
sign-in through token storage to an authenticated list, before the app grows to projects, notes and contacts.

## What Changes

- New Expo (React Native, TypeScript) app in `apps/todo-sql/mobile/`; `apps/todo-mobile/` is left untouched.
- Sign-in with email and password against `POST /auth/login`; the bearer token is kept in `expo-secure-store`;
  sign-out clears it; any 401 returns the user to sign-in.
- One screen for the signed-in user's personal tasks (no project): list, add, mark done, delete.
- Backend URL from `EXPO_PUBLIC_API_URL`; plain HTTP allowed for development, HTTPS expected for release builds.
- Expo Router with two routes (sign-in, tasks) behind an auth guard, so later screens are added as files.
- A `mobile` component (`tech_profile: react_native_expo`) in the todo-sql blueprint that imports the backend, so call
  contracts are checked.
- No backend change.

Out of scope: projects and project tasks, notes, contacts, registration, admin screens, offline use, push
notifications, release signing and store publishing.

## Capabilities

### New Capabilities
- `mobile-auth`: signing in on the phone, keeping the token safely, signing out, and recovering from an expired token.
- `mobile-personal-tasks`: seeing, adding, finishing and deleting the signed-in user's own tasks.

### Modified Capabilities

None. The backend API is unchanged.

## Impact

- New code: `apps/todo-sql/mobile/` (app and Jest tests).
- Blueprint: `apps/todo-sql/blueprint/main.graph.yaml` gains a `mobile` component and its import of the backend.
- Dependencies: `expo-secure-store`, `expo-router`.
- Docs: `docs/DEV/readme-todo-sql.md` phase 10 moves from "not started" to in progress.
