# graph/: entity index (generated summary)

Files: `graph/NODES.jsonl` (entities), `graph/EDGES.jsonl` (typed links), `DEADLINES.jsonl` (dated obligations) and `decisions/JOURNAL.jsonl` (decisions). Schema: `.kit/memory/framework/docs/GRAPH-DESIGN.md`. This file holds counts and record ids only; personal values stay in the JSONL files.

`python3 .kit/memory/framework/tools/graph_summary.py --write` regenerates the "Counts" and "Open gaps" sections.

## Conventions used in this data set

## Query

```bash
python3 .kit/memory/framework/tools/graphlib.py check
python3 .kit/memory/framework/tools/graphlib.py upcoming 180
```
