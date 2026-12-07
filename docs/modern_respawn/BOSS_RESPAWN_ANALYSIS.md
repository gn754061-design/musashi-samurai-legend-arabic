# Phase 6 — Boss Respawn Analysis

Complete inventory of all **20 Boss scenes** (`Boss*.rel` in `manifest.json`):

| Area | Scene | Overlay | Type | Modern Respawn V1 Behavior |
|---|---|---|---|---|
| Area 0 | 121 | `BossGandrake.rel` | Duel/Story (`PL::chkAreaDuel`) | Vanilla (`Area 0` excluded) |
| Area 1 | 7 | `BossScorpion.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 1 | 9 | `BossFogRoid.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 2 | 13 | `BossKraken.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 4 | 5, 6 | `BossGorger.rel` | Story Boss (2-stage) | **Auto-anchor on each room entry -> Instant Boss Retry** |
| Area 4 | 11, 22 | `BossArakulia.rel` | Story Boss (2-stage) | **Auto-anchor on each room entry -> Instant Boss Retry** |
| Area 5 | 14 | `BossAsura.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 6 | 13 | `BossShiraz.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 6 | 14 | `BossAlveil.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 6 | 15 | `BossDukas.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 6 | 18 | `BossGandrake.rel` | Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 6 | 23 | `BossShadow.rel` | Final Story Boss | **Auto-anchor on room entry -> Instant Boss Retry** |
| Area 7 | 5, 6, 13, 31, 32, 39 | 6x Boss `.rel` | Arena Matches | Vanilla (`Area 7` excluded, returns to Arena desk) |

Because `CGame::preSetupAtel` runs right as Musashi enters each story boss room (before combat starts), `setAnchor(0)` snapshots `CGameWork` at room entry; dying to the boss and choosing Continue immediately reloads the boss room with full HP/MP and fresh boss AI instead of sending the player back to the chapter start.
