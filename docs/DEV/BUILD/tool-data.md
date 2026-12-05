# Tool data in blueprints (`uses:`)

A node can name MCP tool calls whose results the model is given when it writes that node. Use it for facts that exist
only as data or in files the specification would otherwise have to copy: a database schema, the classes a style sheet
defines, a record from a service.

```yaml
form:
  nodes:
    migration_005:
      file: app/migrations/005_task_fields.sql
      composed_of: [sql_ddl, migration_004]
      uses:
        - {server: appgraph, tool: sql_schema, args: {directory: app/migrations, before: "005"}, as: "schema before this migration"}
```

Needs dd-mcp: `pip install "app-graph[mcp]"`.

## Who runs what

The build calls the tools, before it asks the model. The model gets no tools. A blueprint names a server; it cannot say
what that name starts. Servers are:

- `appgraph`, built in (`appgraph.mcp_server`), read-only and confined to the component's output folder:

  | Tool | Arguments | Returns |
  |---|---|---|
  | `read_file` | `path` | a text file (not secrets or databases; 60 kB) |
  | `sql_schema` | `directory` (`app/migrations`), `before` | the schema the `*.sql` files produce in an in-memory SQLite database |
  | `css_classes` | `paths` | the classes and custom properties of style sheets |

- any server in the `mcpServers` JSON file given with `appgraph build --mcp-config FILE`.

The blueprint chooses the arguments and the results are sent to the model, so limit a user server with dd-mcp's
`allowTools`, and read a blueprint you did not write before giving it servers.

A node can read only what is on disk when it is built: declare the files as dependencies (`composed_of`, `depends_on`).

## Rules

- A malformed entry, a missing dd-mcp or an unknown server stops the build before any model call.
- A tool error, or a result over 40 000 characters, stops the build.
- The result is part of the node's cache key: changed data regenerates that node. Its dependents are not invalidated by
  it, because their keys are computed from the blueprint alone.
- Tools run on every build, cached or not, so keep them read-only and repeatable. A result that changes each time (a
  timestamp) defeats the cache.

## Replies that are not code

A model sometimes answers with a tool call written as text (`Glob(pattern=...)`). The node check now refuses it, and any
reply that is not the file's content, so the refine step asks again. If no file gets written for a node, the build does
not pass even when the tests do.
