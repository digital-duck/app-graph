There are two main GitHub projects called GraphSpec—one focused on spec-driven development as a knowledge graph (brandonburrus/graphspec) and another on minimal state-and-event process contracts (justinphilpott/graphspec). [1] (https://github.com/justinphilpott/graphspec), [2] (https://github.com/brandonburrus/graphspec)

1. Spec-Driven Knowledge Graphs (brandonburrus/graphspec)

• What it is: A CLI and library for authoring software specs as a queryable knowledge graph rather than a monolithic doc.
• Format: Open Knowledge Format v0.1 bundles—directories of Markdown files with YAML frontmatter and typed cross-links.
• Workflow: Pull just the subgraph relevant to a component, check coverage, or order work (see the GraphSpec documentation site for CLI examples like graph, coverage, and order). [1] (https://graphspec.dev/), [2] (https://github.com/brandonburrus/graphspec)

2. State & Event Process Contracts (justinphilpott/graphspec)

• What it is: A Go-based CLI and minimal text-first language for describing process logic as states and events—intentionally non-executable (no timing, concurrency, side effects, or variables).
• Format: Standalone .graph files or fenced graph blocks inside Markdown specs/skills.
• Install & check
```bash
go install github.com/justinphilpott/graphspec/cmd/graphspec@latest
graphspec check path/to/spec.graph
```

Use code with caution.
 [1] (https://github.com/justinphilpott/graphspec)

Other graphspec Repos

• USCqserver/graphspec-paper: Data and notebooks for GraphSpec: Whole-Chip Hamiltonian Spectroscopy by Graph Coloring (unrelated to software specs). [1] (https://github.com/USCqserver/graphspec-paper)
If you're evaluating either for a real repo, let me know your:
• Primary goal (subgraph context slicing, coverage checks, or state-machine guardrails)
• Existing spec format (Markdown docs, OpenSpec-style artifacts, or code annotations)
I can map how it would fit into your current workflow.
