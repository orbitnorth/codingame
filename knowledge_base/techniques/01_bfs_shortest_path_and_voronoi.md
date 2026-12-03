# Technique 1 — Multi-Source BFS, Flood-Fill & Voronoi Partitioning

## When to Use
- Grid or graph games (`15×15` to `40×40` grids, `< 100` nodes) where **reachability, shortest paths, or territory control** drives victory (*SnakeByte*, *Ants*, *Ocean of Code*, *Tron Battle*, *Cellularena*).

## Core Patterns

### 1. Multi-Source BFS (Precomputed Base/Unit Distances)
Compute `dist[cell]` and `nearest_source[cell]` in $O(V + E)$ once (or per turn):
```python
from collections import deque

def multi_source_bfs(sources: list[int], neighbors: list[list[int]], blocked: set[int]) -> dict[int, int]:
    dist = {}
    q = deque()
    for s in sources:
        if s not in blocked:
            dist[s] = 0
            q.append(s)
    while q:
        u = q.popleft()
        d = dist[u] + 1
        for v in neighbors[u]:
            if v not in blocked and v not in dist:
                dist[v] = d
                q.append(v)
    return dist
```

### 2. Voronoi Territory Evaluation
Run BFS from your candidate move (`dist_me`) and multi-source BFS from all opponents (`dist_opp`). Your **Voronoi score** is the number of cells you reach strictly sooner (`dist_me[c] < dist_opp.get(c, INF)`).
- **Why it wins:** Approximates future territory and survival lifespan without needing full game-tree rollouts (used in *Tron Battle* to beat `boss` `100` vs `90`).
- **Tie-breaker:** Break equal Voronoi scores by total reachable area (`len(dist_me)`) and local open-neighbor degree (`free_deg`) to avoid narrow corridors.
