# Setting up app-graph

This page gets a machine ready to validate, build and run app-graph apps. Once it's done, the
[Tutorial](Tutorial.md) walks through a first build and the [User Guide](User-Guide.md) has every
command.

What you need depends on what you'll do:

| To | You need |
|---|---|
| Validate, order, report, prettify, drift without `--llm` | Python 3.11+ and app-graph |
| Build a component or an app | the above, plus a model (`--llm`) and Docker |
| Build or run a Vue frontend | the above, plus Node.js 22.12 or newer |
| Browse blueprints in Graph IDE | Python with the `ide` extra, plus Node.js |

## 1. Python and app-graph

app-graph needs Python 3.11 or newer (its recipe runtime, GraphLang, does).

```bash
conda create -n graf python=3.11
conda activate graf

# from a checkout of github.com/digital-duck/app-graph
pip install -e ".[dev]"

# or the released package
pip install app-graph
```

This installs the `appgraph` command and its short alias `agr`, plus three libraries:

- `graflang`, the GraphLang runtime that runs the build recipes
- `dd-llm`, the model adapters
- `zinet`, the graph algorithms

Check it:

```bash
appgraph --help
agr --help                 # the same CLI
graf --version             # the GraphLang CLI, used to validate or draw a recipe
```

## 2. A model

`build`, `extract --llm` and `drift --llm` call a model through a dd-llm adapter, chosen with
`--llm ADAPTER[:MODEL]`. Everything else makes no model call.

| Adapter | Needs |
|---|---|
| `claude_cli` (the default) | the `claude` command (Claude Code), logged in. It uses your Claude subscription: the adapter removes `ANTHROPIC_API_KEY` from the call's environment so the CLI never bills the API by accident |
| `anthropic` | `ANTHROPIC_API_KEY` |
| `openai` | `OPENAI_API_KEY` |
| `gemini`, `gemini_cli` | a Gemini key, or the `gemini` command |

Examples: `--llm claude_cli` (the adapter's default model), `--llm claude_cli:claude-sonnet-5-5`,
`--llm anthropic:claude-sonnet-5-5`.

Check `claude_cli` works before a long build:

```bash
claude --version
echo "Reply with the word ok." | claude --print
```

## 3. Docker, for builds

A build runs every component's tests in a container with no network, so generated code never runs
directly on your machine. Install Docker and make sure your user can run it (`docker ps` works without
`sudo`).

**Python components** use one image. Build it once, from a checkout:

```bash
docker build -t appgraph-verify:py3.12 \
  -f src/appgraph/docker/python.Dockerfile src/appgraph/docker
docker image inspect appgraph-verify:py3.12 >/dev/null && echo image-ok
```

**Vue components** use an image made from the component's own `package-lock.json`
(`appgraph-verify-node:<hash>`, from `node:22`). The build makes it automatically the first time it
sees a lockfile, and again whenever the lockfile changes, so the first Vue build takes a few minutes
longer. Nothing from your disk is mounted into either container: the code goes in on stdin.

## 4. Node.js, for Vue frontends

The example apps' frontends use Vite 8 and Vitest 5, which need **Node.js 22.12 or newer**
(`^22.12` or `^24`). With nvm:

```bash
nvm install 24
node --version             # v22.12+ or v24.x
```

A Vue component needs a `package-lock.json` before its first build. Run `npm install` once in its
folder (for example `apps/todo/frontend/`). If `npm install` stops with `ERESOLVE`, a plugin's peer
range doesn't cover the Vite version: see Troubleshooting below.

## 5. Graph IDE (optional)

`appgraph ide` is a browser viewer and editor for blueprints. It needs the `ide` extra and one
`npm install` for its frontend:

```bash
pip install -e ".[dev,ide]"        # or: pip install "app-graph[ide]"
cd src/appgraph/graph-ide/frontend && npm install && cd -
appgraph ide --apps-root apps      # open http://localhost:8881
```

## 6. Folders app-graph writes to

| Folder | Holds |
|---|---|
| `~/app-graph/logs/` | every build's run log, component and app summaries, and the generated acceptance tests (`acceptance-<time>/`) |
| `~/app-graph/output/<app>` | `appgraph extract`'s default output |
| `~/app-graph/input/<app>` | where `appgraph build <app-name>` looks for blueprints |
| `~/app-graph/report/` | `report`/`drift --out` with a bare file name |
| `~/app-graph/ide/` | `appgraph ide`'s default `--apps-root` |
| `<component>/.agr_cache/` | the per-node code cache, beside each component's generated code |

Builds may only write under your home folder or the temporary folder: a Cedar policy refuses anything
else before a file is touched.

## 7. Check the whole setup

From a checkout, the test suite checks everything above. It makes no model call (the recipe tests use a
scripted model), and the build tests are skipped when Docker or the image is missing:

```bash
pytest                     # about 2½ minutes with Docker
appgraph validate apps/todo/blueprint/main.graph.yaml
```

Then try a real build of the todo app: the [Tutorial](Tutorial.md) starts there.

## Troubleshooting

- **`appgraph: command not found`**: the console scripts are in another environment. `conda activate
  graf`, or check `pip show -f app-graph`.
- **A build says it needs Docker, or can't find `appgraph-verify:py3.12`**: build the image (step 3)
  and check `docker ps` works without `sudo`.
- **`claude_cli` calls fail or hang**: run `claude` once by hand to log in; long builds may hit your
  plan's session limit, after which a rerun resumes from the cache.
- **`npm install` fails with `ERESOLVE`** (for example `@vitejs/plugin-vue@5` with `vite@8`): upgrade the
  plugin to a version whose peer range includes your Vite, e.g. `npm install -D @vitejs/plugin-vue@^6`.
  `npm view <package> peerDependencies` shows the range.
- **A Vue build ends `no_tests` with "No package-lock.json"**: run `npm install` in the component folder
  once.
- **`git pull` says `ssh: connect to host github.com port 22: Connection refused`**: usually a passing
  network problem. If it persists, a network is blocking port 22; GitHub also accepts SSH on port 443
  (`Host github.com / HostName ssh.github.com / Port 443` in `~/.ssh/config`).
