# Review 22: lab head, FULL 2-up v3 / v3_band (2026-12-19)

Inputs: Mac slice (commit 6d89a69, Orca 2.5.3 CLI, no rearrange, no warnings), independent container re-check of v3 G-code (v3_tools/cov.py + cov2.py, alignment 0.2 mm on both halves).

## Facts
- Inner strip along the band (ledge masks, 374 mm2/half): v2 5.7% strict; v3 87.7/86.5% strict, 96-97% within 1 mm (container re-check: 90.5/91.0% strict on faces reached by the sampler). Confirmed.
- v3: 37 h 58 min, 375.6 g (+3 h 13, +37.5 g vs v2). Nozzle changes 908, 419 at z <= 55 (v2: 206).
- v3: strip supports abut the band, contact ~12% of band area (v2 4-5%). Band blocker kept.
- v3_band: 39 h 39 min, 387.4 g; band 97% on support with Support for ABS interface.

## Critics
- Process: doubling of nozzle changes in z <= 55 raises the risk of pause marks on the visible band (z 10-45). Unmeasured; accept, check on the print.
- Surface: 12% band contact is at the band edge next to the strip; possible lateral scar along that edge. Smaller risk than the sag Egor sees today.
- v3_band: contradicts Egor's own rejection of full-band support (removal, scarring the visible face) and review 17/19 reasoning. No new evidence.

## Decision
- **GO v3** as is (cygnus_top_X2D_ABS-GF_FULL_2up_v3_fixed.3mf). Replaces v2.
- **v3_band: NO-GO** unless Egor explicitly chooses it after seeing the v3 print.
- Judging the print (pre-registered, unchanged + 2 items): band 0-3 raking light (usable <= 1); lip and boss intact; SfA removal and underside 0-3; **inner strip along the band 0-3 vs Egor's old prints**; **pause/nozzle-change marks on band z 10-45 and scar along band edge** (yes/no, photo).
