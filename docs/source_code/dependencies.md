---
icon: material/graph-outline
tags:
  - pvgis
  - Python
  - Dependencies
  - Dependency Tree
---

# Dependency tree

These diagrams are generated **at build time**. They reflect the
**installed** `pvgis` package and its resolved dependencies in that environment
([pipdeptree](https://pypi.org/project/pipdeptree/) is required).

## Left–right layout

Easier to scan on wide screens.

```bash exec="true" result="mermaid"
pipdeptree -p pvgis --mermaid 2>/dev/null |
    sed 's/flowchart TD/flowchart LR/' |
    sed 's/\.dev.+"\]$/"]/;s/\+d.*"\]$/"]/'
```

## Top–down layout

```bash exec="true" result="mermaid"
pipdeptree -p pvgis --mermaid 2>/dev/null
```
