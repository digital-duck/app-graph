# Project Manager (mobile)

An Android app (Expo SDK 58, React Native, TypeScript) on the [`todo-sql`](../README.md) backend. A bottom tab bar has
**Tasks** (the signed-in user's personal tasks: list, add, edit, tick, delete, search, filter) and **Projects** (the
user's projects with progress, members, milestones and their tasks, by role) **Notes** (note, article, video, book,
link: search, filter, read, add, edit, delete) and **Contacts** (people and organisations with emails, phones, addresses and urls). Comments and links on tasks and notes come in a later change (graph-store changes `app-graph__add-todo-sql-mobile`,
`app-graph__add-todo-sql-mobile-task-edit`, `-projects`, `-project-team`, `-project-tasks`, `-notes`, `-contacts`).

**The code is generated.** Everything in `src/` is written by `appgraph build` from the blueprint in
[`../blueprint/mobile/`](../blueprint/mobile/); the tests in `tests/` are the hand-written acceptance suite. To change
the app, change the blueprint (and the tests), then rebuild: see "Changing the app" below.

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
| 4 | Tick it | It leaves the list (done tasks are hidden). Turn on **Show done**: it is there, ticked. Untick it: it is open again |
| 5 | Delete it | It asks first; after you confirm, it goes |
| 6 | Pull down on the list | It refreshes |
| 7 | Tap **Logoff**, force-close Expo Go, reopen the project | The sign-in screen |
| 8 | Sign in again, stop the backend and restart it with a *different* `APP_SECRET_KEY`, tap a task | "Your session ended" and back to sign-in |
| 9 | Tap a task's title | The "Edit task" screen with its title, description, status, priority and due date |
| 10 | Change the title, the status and the priority, tap Save | Back on the list with the change; the web app shows it too |
| 11 | Edit again, tap Pick date, choose a day, Save; then edit, tap Clear, Save | The date appears as "Due ..." in the list; then it is gone |
| 12 | Edit, empty the title, tap Save | "A title is needed." and nothing is sent |
| 13 | Set a due date in the past on an open task | A red "Overdue" appears; a done task with a past date has none |
| 14 | Type in "Search tasks" and wait a moment; pick a status | The list narrows; with no match it says "Nothing matches." and **Clear filters** resets it |
| 15 | Delete a task in the web app, then Save an edit of it on the phone | The screen closes and the task is gone, with no error |
| 16 | Edit a task, change a field, tap Cancel | Back on the list, nothing changed |
| 17 | Look at the bottom of the screen | A tab bar with **Tasks** and **Projects**; Tasks is selected |
| 18 | Tap Projects | The list: name, status, your role, "<n> open of <m> tasks", due date, a progress bar and "<done> of <total> done" |
| 19 | Type words in "Search projects", pick a status and a role, turn on Overdue only | The list narrows as you go; with no match it says "Nothing matches." and **Clear filters** resets it |
| 20 | Tap New project, leave the name empty, tap Create project | "A name is needed." and nothing is sent |
| 21 | Fill in a name, pick a status and a start and a due date, tap Create project | The new project's screen opens, and you are its Owner |
| 22 | Tap Edit project, change the name, tap Save | The screen shows the new name; the web app shows it too |
| 23 | Open a project where you are a **member or viewer** (add yourself that role in the web app) | No Edit project and no Delete project buttons; as a **manager**: Edit but no Delete |
| 24 | On a project you own, tap Delete project | It asks, naming the tasks that go with it; Cancel changes nothing; Delete returns to the Projects tab without it |
| 25 | Tap Back from a project; tap Logoff on the Projects tab | Back returns to the Projects tab; Logoff shows the sign-in screen |
| 26 | Open a project you own; scroll below its fields | **Team** (each member's email and role) and **Milestones** (name, due date, "<done> of <total> tasks") |
| 27 | Under Team, type an email of another account, pick a role, tap Add member | The member appears; an unknown email shows the server's message and keeps what you typed |
| 28 | Tap another role on a member row; tap Remove on a member | The row shows the new role; the removed member disappears (the web app agrees) |
| 29 | Under Milestones, type a name, tap Add milestone; then Edit it (rename, change date) and Save | The milestone appears, then shows the new name and date |
| 30 | Tap Delete on a milestone | It asks first; Cancel keeps it, Delete removes it |
| 31 | Open a project where you are a **member or viewer** | Team and Milestones are listed, with no add, role, remove, edit or delete controls; as a **manager**, controls show but the Owner role is not offered |
| 32 | Tasks tab: repeat steps 5-12 (add, tick, search, filter, edit, delete) | Everything behaves and looks as before; the rows, the Edit screen and the filters were rebuilt on shared blocks and must not change |
| 33 | Add a task "Idea: ..." on the Tasks tab; open it; scroll below Save and tap **Move to project** | A list of your projects where you are owner, manager or member (not a viewer) |
| 34 | Tap **Move to <project>** | Back on the Tasks tab: the idea is gone from the personal list |
| 35 | Open that project in the web app | The idea is there as a project task, with its title, description, status, priority and due date unchanged |
| 36 | With an account that has no writable project, open a task and tap Move to project | "No project where you can add tasks." |
| 37 | Open a project, tap **Tasks** | "Project tasks" with the project's name, its tasks (status tick, priority, due date, "Assigned to <email>", "Milestone <name>", "Tags: ...", "Blocked" when it waits on another task) |
| 38 | Tap **Add task**; fill a title, description, status, priority, a due date, pick an assignee, a milestone, type tags like `docs, v1`; tap Create task | Back on the list with the new task and its assignee, milestone and tags; the web app shows it too |
| 39 | Open a task, change the title and the assignee, tap Save; open it again, choose Nobody and None, Save | The changes show; clearing the assignee and milestone removes those lines |
| 40 | Tick a task, untick it; delete one (confirm) | It becomes done and back to backlog; a deleted task is gone |
| 41 | Turn on **Assigned to me**; pick Done under the status choice; **Show done** | Only your tasks; only done ones; with no match "Nothing matches." and **Clear filters** resets |
| 42 | As a **viewer** of a project (add yourself as viewer in the web app) open its Tasks | The list and a task's fields are readable; no Add task, no delete, no Save |
| 43 | As a member whose role was changed to viewer in the web app, tick a task before reloading | The server's message is shown and the list reloads with read-only rows |
| 44 | Open the **Notes** tab | "Notes: N", a search box, filters for kind, tag and scope, and the notes (kind, project or "Personal", tags, a short excerpt) |
| 45 | Tap **Add note**, give a title, pick kind **link**, add a url and tags, **Create note** | Back on the list, the note shows as Personal |
| 46 | Add a note with the project chosen under "Where" (only projects where you may write are offered) | It shows with the project's name; a blank title shows "A title is needed." |
| 47 | Type in the search box; pick a kind, a tag, **Personal**, then a project | The list narrows each time; with no match "Nothing matches." |
| 48 | With more than 20 notes (or add a few) tap **Load more** | The next notes are appended; the button goes away at the end |
| 49 | Open a note with a url and tap **Open link** | The address opens in the phone's browser |
| 50 | **Edit**, change the title and tags, **Save**; then **Edit** and **Cancel** | The saved note is shown; Cancel changes nothing |
| 51 | **Delete note**, **Cancel**, then again and **Delete** | Nothing happens on Cancel; the note is gone and you are back on the list |
| 52 | Open a project note written by someone else, as a member (not manager) | You can read it but there is no Edit or Delete note |
| 53 | Open the **Contacts** tab | "Contacts: N", a search box, filters for kind, tag and scope (the same scope and tag choices as Notes), and the contacts (kind, organisation, job title, project or "Personal", tags) |
| 54 | **Add contact**: a person with a name, job title, tags, and with **Add detail** an email (label "work"), a phone and an address; **Create contact** | Back on the list; the contact shows as Personal |
| 55 | Add a contact of kind **organisation** into a project (under "Where") | It shows with the project's name; a blank name shows "A name is needed." |
| 56 | Open a contact, tap its email, then its phone, then a web address | The mail app, the dialler and the browser open with that value; an address is plain text |
| 57 | **Edit**: change the name, change a phone number, remove one detail, **Add detail**, **Save**; then **Edit**, **Cancel** | The saved contact shows the new details; Cancel changes nothing; a bad email shows the server's message and keeps what you typed |
| 58 | Search, then pick a kind, a tag, **Personal**, a project; with more than 20 contacts tap **Load more** | The list narrows each time ("Nothing matches." when empty); the next contacts are appended |
| 59 | **Delete contact**, **Cancel**, then again and **Delete** | Nothing on Cancel; the contact is gone and you are back on the list |
| 60 | In the web app link a task and a note to a contact; open the contact on the phone and tap each linked item | "Linked tasks" and "Linked notes" show; each opens its task or note |
| 61 | As a member (not manager) open a contact written by someone else in a project | You can read it, tap its details, but there is no Edit or Delete contact |
| 62 | Open **Notes** again and use the scope and tag choices | They look and work as before (they now come from the shared filters) |
| 63 | Look at the top of each of the four tabs | One compact row: the title, a small **+**, and on the right your email above **Logoff**; each tab has an emoji icon (no crossed boxes) |
| 64 | Tap **+** on Projects, Notes and Contacts | The new project, note or contact screen opens; there is no big Add button under the filters |
| 65 | On Tasks, tap **+** twice; add a task; tap **+** again | The quick-add row shows, hides, closes itself after an add, and shows again |
| 66 | Look at the search box on all four tabs | The same box with a magnifier emoji on each (Tasks matches the others); Notes and Contacts have no All / Personal / project boxes (the search box is covered again in 69) |
| 67 | On each list tab look at the filters | Dropdowns, not rows of buttons: Tasks **Status** (All, Backlog, In progress, Done); Projects **Status** (Any, Planned, ...) and **Role** (Any, Owner, ...); Notes **Type** (All, note, article, ...) and **Tag**; Contacts **Type** (All, person, organisation) and **Tag**; the Show done, Assigned to me and Overdue only boxes stay |
| 68 | Open a dropdown, pick a choice; open it and tap outside | The list narrows to the choice and the button shows it ("Status: Done"); tapping outside closes it and changes nothing |
| 69 | Look at the search box on each tab | The 🔍 is at the right end of the box, like the + after the title |
| 70 | Open a project, a project's tasks, a note and a contact | **Back** (and **Tasks** on the project) are blue with white text |
| 71 | Open a project task, then a note; look below the fields | A **Comments** section with a small **+**; comments oldest first with author, date and text |
| 72 | Tap **+** in Comments, write a comment, **Post**; then **Post** with nothing typed | The comment appears at the end and the box closes; an empty one shows "A comment is needed." |
| 73 | **Delete** one of your comments, **Cancel**, then again and **Delete** | Nothing on Cancel; the comment is gone. Others' comments have no Delete unless you manage the project |
| 74 | As a viewer of a project open a task or note | Comments are readable; there is no **+** |
| 75 | Below the comments, a **Contacts** section: tap **+**, choose a contact in the dropdown, **Link** | The contact is listed with organisation, email and phone and is no longer offered; **Link** with no choice sends nothing |
| 76 | Tap a linked contact; tap **Unlink**, **Cancel**, then again and **Unlink** | The contact opens; nothing on Cancel; the contact leaves the list |
| 77 | In the web app link a contact to a note; open the note on the phone | It shows under Contacts; the contact's screen lists the note under "Linked notes" |

Tasks you add or change should also appear in the web app under the same account.

### If something goes wrong

- **Red message "Network request failed" or a timeout:** the message shows the address the app tried. Open
  `http://<that address>:8000/docs` in the phone's browser. No page means Wi-Fi or the firewall (ports 8000 and 8081).
- **"Failed to connect to /<ip>:8000" while the web app works on the computer:** the backend is listening on
  `127.0.0.1` only (started without `--host 0.0.0.0`, e.g. for the web app). Stop it and restart with `--host 0.0.0.0`.
  `ss -ltn | grep 8000` should show `0.0.0.0:8000`, not `127.0.0.1:8000`.
- **Wrong address (the computer has several network interfaces):**
  `EXPO_PUBLIC_API_URL=http://<computer ip>:8000 npx expo start`.
- **Expo Go says "Failed to download remote update", or the QR code shows an address the computer no longer has**
  (the computer has wired and Wi-Fi at once, and the Wi-Fi address changes): `ip -br -4 addr` lists the addresses;
  pick the wired one (`enp0s31f6`) and pin it: `REACT_NATIVE_PACKAGER_HOSTNAME=<wired ip> npx expo start`. The app
  takes the backend's address from Metro's, so this fixes both. To read the wired address for you:
  `REACT_NATIVE_PACKAGER_HOSTNAME=$(ip -4 -o addr show enp0s31f6 | awk '{print $4}' | cut -d/ -f1) npx expo start`
  (`enp0s31f6` is this computer's wired interface; use the name `ip -br -4 addr` shows for yours).
  Either way, **Enter URL manually** in Expo Go with `exp://<wired ip>:8081` always works while Metro is running.
- **"Could not connect to development server" when reopening:** terminal 2 isn't running.
- **Signed out unexpectedly:** the backend restarted with a different `APP_SECRET_KEY`, or the 24-hour token expired.
- Send me the step number, what you saw, and the last lines of terminal 1.

## Pointing the app at another backend

`EXPO_PUBLIC_API_URL` sets the server address. In development it defaults to `http://<this computer>:8000`.
Copy `.env.example` to `.env`, or prefix the command (`EXPO_PUBLIC_API_URL=http://192.168.1.20:8000 npx expo start`),
then restart Expo. A **release build refuses `http://`**; use an `https://` address.

## Changing the app

The blueprint is split like the web frontend's: `app.graph.yaml` (entry) with the parts `shell.graph.yaml` (HTTP client,
token storage, auth state, root layout, tab bar, screen header), `auth.graph.yaml`, `tasks.graph.yaml` and
`projects.graph.yaml`, `team.graph.yaml`, `task_blocks.graph.yaml` (the pieces personal and project tasks share) and `project_tasks.graph.yaml` (a project's tasks: the formal, team side; personal tasks are the informal quick list) and `notes.graph.yaml` (the Notes tab), `list_blocks.graph.yaml` (scope and tag filters Notes and Contacts share) and `contacts.graph.yaml` (the Contacts tab). Each node names its file, its
interface and a contract; a contract must state every visible text, role, label and route the tests check.

```bash
# from the repo root, with appgraph from the graf environment
appgraph validate apps/todo-sql/blueprint/main.graph.yaml      # blueprint and call contracts against the backend
appgraph order apps/todo-sql/blueprint/mobile/app.graph.yaml   # build order of the nodes
```

To build into a scratch folder (nothing in `apps/todo-sql/mobile/` changes until you copy the result):

```bash
OUT=/tmp/mobile-out; mkdir -p $OUT
cp -r apps/todo-sql/mobile/{tests,package.json,package-lock.json,app.json,tsconfig.json,assets} $OUT/   # a redirected build does not seed these
appgraph build apps/todo-sql/blueprint/mobile/app.graph.yaml --output-dir $OUT
rsync -a --delete $OUT/src/ apps/todo-sql/mobile/src/
```

The build generates the nodes whose contract changed (the rest come from its cache), runs the tests in a container
without network, and repairs failures a few times. Then check in place with `npm test` and `npm run build`.

## Tests

```bash
npm test        # Jest, network and secure storage mocked
npm run build   # type check
```

## Layout

| Path | What it is |
|---|---|
| `src/app/` | Expo Router routes: `sign-in.tsx`, `_layout.tsx` (auth guard), `(tabs)/` (`_layout.tsx` tab bar, `index.tsx` personal tasks, `projects.tsx` projects, `notes.tsx` notes), `note/[id].tsx` (read, edit a note), `note/new.tsx` (add), `contacts.tsx` (tab), `contact/[id].tsx` (read, edit a contact), `contact/new.tsx` (add), `task/[id].tsx` (edit a task), `project/[id].tsx` (a project), `project/new.tsx` (create), `project/[id]/tasks.tsx` (its tasks), `project/[id]/task/[taskId].tsx` and `new.tsx` (edit, add a project task) |
| `src/projectsApi.ts` | The project and progress calls, and the names of statuses and roles |
| `src/notesApi.ts`, `src/contactsApi.ts` | The note and contact calls |
| `src/teamApi.ts` | The member and milestone calls of a project |
| `src/projectTasksApi.ts` | The task calls of one project |
| `src/components/` | `TaskRow`, `TaskCoreFields`, `TaskFilters` (shared by personal and project tasks), `DueDateField`, `MemberList`, `MilestoneList`, `ProgressBar`, `ProjectForm`, `ProjectTaskFields`, `ScreenHeader`, `NoteRow`, `NoteFields`, `ContactRow`, `ContactFields`, `ListFilters` (scope and tag choices) |
| `src/http.ts` | The HTTP client: bearer token, errors, 401 hook, the https rule |
| `src/authApi.ts`, `src/tasksApi.ts` | The auth and task calls to the backend |
| `src/labels.ts` | Status and priority names, the overdue rule |
| `src/components/DueDateField.tsx` | The due date control (Android date dialog) |
| `src/auth.tsx` | Signed-in state: restore, sign in, sign out |
| `src/storage.ts` | The token in secure storage |
| `tests/` | Jest tests, network and secure storage mocked |
| `../blueprint/mobile/` | The blueprint (entry and parts), checked against the backend's contracts; `src/` is generated from it |
