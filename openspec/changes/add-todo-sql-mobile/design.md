# Design

## Context

todo-sql's API needs a bearer token on every route except `/auth/status`, `/auth/login` and the first registration
(`auth_routes.py`). The token is a JWT valid for 24 hours with no refresh route. Personal tasks are `GET/POST /tasks`
(`personal=true` limits the list to them) and `PATCH/DELETE /tasks/{id}`; a personal task has `project_id: null`.
CORS applies only to browsers, so the phone needs no backend change; the Expo web preview would need its origin
added later and is not a goal here. The old `apps/todo-mobile/` (one screen, no auth) is the starting point for the
build and test setup (Expo SDK 58, Jest, `tsc`) but not for the code. See proposal.md for motivation and scope.

## Goals / Non-Goals

**Goals:**
- A framework a later change can extend with one file per screen: client, auth state, route guard, test setup.
- The same permission rules as the web app, enforced by the server and only surfaced by the app.

**Non-Goals:**
- Any backend change, token refresh, remember-me beyond the token's 24 hours, or offline caching.
- Web or iOS targets; Android through Expo Go (and later a dev build) is the target.

## Decisions

- **Folder: `apps/todo-sql/mobile/`.** Keeps "everything inside `apps/todo-sql`" and the blueprint beside the code.
  Alternative: a shared folder with `todo-mobile`; rejected because the two apps have different APIs.
- **Expo Router with two routes (`sign-in`, `tasks`) under an auth guard.** The guard reads the auth state and
  redirects, so adding Projects, Notes or Contacts later means adding route files. Alternative: a single component
  switching on state, which is smaller now but is the navigation rewrite we are avoiding.
- **Token in `expo-secure-store`, mirrored in memory.** The in-memory copy is what the client reads on each request;
  the store is read once at start-up. Alternative: AsyncStorage, rejected because it is plain text on the device.
- **One API client module** takes the base URL and a token getter, adds `Authorization`, and turns responses into
  typed results or one error type carrying status and message. A 401 calls a single `onUnauthorized` hook that the
  auth state sets to sign out. Screens never call `fetch`.
- **Base URL from `EXPO_PUBLIC_API_URL`**, defaulting in development to the Expo host on port 8000 as `todo-mobile`
  does. In a release build (`!__DEV__`) a non-HTTPS URL makes the client throw before any request, so the token is
  never sent in clear text. Android release builds block plain HTTP anyway; this gives a clear message first.
- **List from `GET /tasks?personal=true&assigned_to_me=false`.** `personal=true` limits the list to personal tasks.
  The client sorts unfinished tasks first. Done is `status: "done"` and reopen sets `status: "backlog"`, since the
  API has three states and the app shows two.
- **Server is the source of truth.** After add, toggle or delete, the app updates its list from the response. On a
  failure the list is left as it was and the error is shown; a 404 removes the task, since it is already gone.
  No optimistic updates in this slice.
- **Blueprint:** a `mobile` component with `tech_profile: react_native_expo` imports the backend and lists the routes
  it calls (`/auth/login`, `/tasks`, `/tasks/{id}`), so `appgraph validate` checks the contracts.

## Risks / Trade-offs

- [Token lasts 24 hours, no refresh] -> the user signs in again after expiry; the 401 path makes this a normal flow.
- [Expo Go on SDK 58 may not match the Play Store build] -> keep the README's APK note; SDK pin stays with `todo-mobile`.
- [Secure storage is unavailable in Jest and the web preview] -> wrap it behind a small module the tests replace.
- [`status` mapping loses `in_progress` on a toggle] -> a task shown as done and then reopened returns to `backlog`;
  acceptable until the app shows a task's full status.
- [Blueprint contract tooling for `react_native_expo` is new for this app] -> start with the `mobile` component's
  import and routes only; add interfaces per screen as they are built.

## Migration Plan

Additive: a new folder and a blueprint component. Rollback is deleting `apps/todo-sql/mobile/` and the component.
