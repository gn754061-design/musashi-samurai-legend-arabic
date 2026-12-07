# Musashi: Samurai Legend (SLUS-20983) — Known Issues & Scope Boundaries

1. **Late-Game / Multi-Phase Boss & Crystal Playthrough Coverage:** Automated PCSX2 runtime QA verified `Area 1 Scene 11` (`prev_scene=0x1000a`) across 5 consecutive death/respawn cycles plus static verification of all 11 `EF2230` crystal scenes and 20 boss scenes. Full end-to-end playthrough testing across all Areas 2–6 boss rooms and all 11 physical crystals is recommended during user playtesting.
2. **Ride & Slash Minigames (`Area 1 Scene 3 & 17`):** Intentionally excluded from auto-anchoring because they lack `.ABC` ATEL scripts; death there falls back cleanly to the prior anchor.
3. **Physical PlayStation 2 Hardware:** Pure MIPS-III / R5900 static binary patch with zero emulator dependencies, but not yet verified on physical PS2 console hardware.
