# GLEIF Legal Entity Records

Snapshot of [GLEIF](https://www.gleif.org/) Level 1 (who is who) and Level 2 (who owns whom) data for the entities in `../aliases/entity_aliases.csv` and every parent reachable from them, fetched from the public [LEI records API](https://api.gleif.org/api/v1/lei-records). Both files are frozen and only change when the fetch script is re-run.

## Regenerate

```bash
.venv/bin/python scripts/fetch_gleif.py
```

## Level 1 entities - gleif_l1.csv

| Code | Description |
| --- | --- |
| `lei` | Legal Entity Identifier |
| `legal_name` | Registered legal name |
| `jurisdiction` | Jurisdiction code, e.g. `GB` |
| `entity_status` | GLEIF entity status, e.g. `ACTIVE` |
| `corporate_group_slug` | Identifier of the corporate group the entity heads. Empty if the entity has a parent in Level 2 |
| `corporate_group_name` | Display name of that corporate group. Empty under the same condition |

Only group roots (entities with no parent) carry a corporate group. Every other entity reaches its group by following its parents in `gleif_l2.csv`.

## Level 2 parent links - gleif_l2.csv

| Code | Description |
| --- | --- |
| `child_lei` | LEI of the consolidated entity |
| `direct_parent_lei` | LEI of its direct parent. Empty when GLEIF reports none |
| `ultimate_parent_lei` | LEI of its ultimate parent |
