# Port Crosswalk

EIA-814 identifies ports with an internal numeric code and carries no UN/LOCODE, while the contract recaps use UN/LOCODE. This crosswalk lets a port that appears in both sources share one identifier.

## Explanation of codes

| Code | Description |
| --- | --- |
| `eia_code` | EIA internal port code (`PORT_CODE`) |
| `unlocode` | UN/LOCODE of the same port |
| `eia_city` | EIA port of entry name (`PORT_CITY`), kept for reference |

## How it is used

`scripts/prepare_eia.py` adds a `port_key` column to the staged EIA file. It is the UN/LOCODE when the EIA code is listed here, and `eia-<code>` otherwise.

## Limitations

- Only 5 ports are listed. The other 22 EIA ports keep their `eia-<code>` key.
- The 5 rows were matched by city name against the recap discharge ports and have not been checked against the official UN/LOCODE list.
