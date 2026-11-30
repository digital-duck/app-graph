"""Write authored `defines`/`contract` text into fief's part graphs: `python apps/fief/scripts/author.py specs.yaml`.

specs.yaml maps node id -> {defines, contract}. Each node is found in whichever part graph under apps/fief/blueprint/fief
defines it; only those two fields change. Used to fill in the skeleton's TODOs one part at a time (see ../PLAN.md).
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent / "blueprint/fief"


class _Literal(str):
    pass


yaml.add_representer(_Literal, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|"))


def main(specs_path: str) -> None:
    specs = yaml.safe_load(Path(specs_path).read_text())
    remaining = dict(specs)
    for part in sorted(ROOT.rglob("*.graph.yaml")):
        text = part.read_text()
        header = "".join(line + "\n" for line in text.splitlines() if line.startswith("#"))
        doc = yaml.safe_load(text)
        nodes = (doc.get("form") or {}).get("nodes") or {}
        changed = False
        for nid in [n for n in remaining if n in nodes]:
            spec = remaining.pop(nid)
            node = nodes[nid]
            if "defines" in spec:
                node["defines"] = spec["defines"].strip()
            if "contract" in spec:
                node.setdefault("spec", {})["contract"] = _Literal(spec["contract"].strip() + "\n")
            changed = True
        if changed:
            for node in nodes.values():                       # keep the interface blocks literal on rewrite
                iface = (node.get("spec") or {}).get("interface")
                if isinstance(iface, str) and "\n" in iface:
                    node["spec"]["interface"] = _Literal(iface)
                contract = (node.get("spec") or {}).get("contract")
                if isinstance(contract, str) and "\n" in contract:
                    node["spec"]["contract"] = _Literal(contract)
            part.write_text(header + yaml.dump(doc, sort_keys=False, width=120, allow_unicode=True))
            print(f"updated {part.relative_to(ROOT)}")
    if remaining:
        sys.exit(f"no part defines: {', '.join(remaining)}")


if __name__ == "__main__":
    main(sys.argv[1])
