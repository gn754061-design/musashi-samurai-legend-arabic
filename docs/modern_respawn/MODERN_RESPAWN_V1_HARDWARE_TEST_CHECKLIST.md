# Musashi: Samurai Legend (SLUS-20983) — Physical PS2 Hardware Test Checklist

Use this checklist when testing `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso` on retail PS2 hardware (OPL / HDD / SMB / MX4SIO / DVD-R):

- [ ] Verify clean boot through Square Enix logo and Arabic Title Menu.
- [ ] Load an existing NTSC-U Memory Card save (verify 100% save compatibility).
- [ ] Enter a dungeon sub-area (e.g., Wellspring Woods / Roquefort Mine / Nebulium Tower), die to enemies, select `متابعة` (Continue), and confirm respawn at the current sub-area entrance (not chapter start).
- [ ] Activate a physical glowing Checkpoint Crystal (`EF2230`), die in that room, and confirm crystal respawn VFX and crystal spawn point still work identically to vanilla.
- [ ] Enter a Story Boss room (e.g., FogRoid, Scorpion, Kraken, Gorger, Arakulia, Asura), die to the boss, select `متابعة`, and confirm immediate boss-room retry with full HP/MP.
- [ ] Die while Modern Sprint (L3) is active and confirm Musashi respawns in normal walk/run mode (not stuck sprinting), and that L3 Sprint, Jump Cancel, and Modern Camera all remain responsive.
- [ ] Confirm Arena (`Area 7`) loss still returns cleanly to the Arena desk without Game Over menu.
