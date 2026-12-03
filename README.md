# CodinGame Workspace

Zero-dependency Python client, CLI, and Agentic Bot-Programming Knowledge Base for CodinGame and **ODC Champions 2026**.

- **For any AI Agent:** Start by reading [`AGENT_GUIDE.md`](AGENT_GUIDE.md).
- **Knowledge Base Index:** [`knowledge_base/README.md`](knowledge_base/README.md) (5 archetypes, 10 algorithm guides, 7 contest concepts, Python 3 & C++17 templates, 7 CLI tools, and 14 solved reference bots).
- **ODC 2026 Docs:** [`ODC_CHAMPIONS_2026.md`](ODC_CHAMPIONS_2026.md), [`ODC_PLAYBOOK.md`](ODC_PLAYBOOK.md), [`ODC_SIMILAR_PROBLEMS_AND_HISTORY.md`](ODC_SIMILAR_PROBLEMS_AND_HISTORY.md).

## Structure

- `cg/client.py` — `CodinGameClient` class covering the CodinGame play REST API v1.
- `cg_cli.py` — CLI wrapper (`browse`, `register`, `info`, `code`, `test`, `submit`, `submissions`, `progress`, `battles --all`, `game`, `leaderboard`, `me`, `squads`, `teams`).
- `knowledge_base/` — Generalized archetypes, techniques, concepts, templates, tools, and 14 solved reference bots.
- `bots/` — Active contest/puzzle bot directories (scaffolded via `knowledge_base/tools/scaffold.py`).
- `.agents/skills/codingame/` — Installed CodinGame agent skill and API references.

## Quick Examples

```sh
# Scaffold a contest/puzzle workspace
python -B knowledge_base/tools/scaffold.py challenge <public_id> --lang python

# Run a test game & submit
python -B cg_cli.py test puzzle mad-pod-racing bots/mad_pod_racing/bot.py --opponents boss
python -B cg_cli.py submit puzzle mad-pod-racing bots/mad_pod_racing/bot.py

# Mine ranked battles & analyze losses
python -B knowledge_base/tools/battle_miner.py puzzle mad-pod-racing --max-loss-logs 5
```
