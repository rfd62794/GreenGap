# GreenGap API Documentation

*Auto-generated on 2026-01-26 18:57*

## Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/state` | GET | Get current grid state |
| `/tick` | POST | Advance simulation by one tick |
| `/seed` | POST | Place a seed at coordinates |
| `/reset` | POST | Reset simulation |
| `/species` | GET | List available species |

## Schemas

### SeedRequest
```json
{
  "x": 0,
  "y": 0,
  "species_id": "lichen"
}
```

### GridState
```json
{
  "tick": 0,
  "terrain": [[0, 0, ...], ...],
  "moisture": [[1.0, 0.75, ...], ...],
  "plants": []
}
```

## Species

| ID | Name | Target | Requirement | Effect |
|----|------|--------|-------------|--------|
| lichen | Arctic Lichen | Rock (0) | Moisture > 0.1 | Converts to Soil (1) |
| fern | Forest Fern | Soil (1) | Moisture > 0.4 | Converts to Loam (2) |
