# Campaign implementation and reference checks

The local TFTD installation supplies MAP, RMP and MCD data, equipment records and the FLOP_INT ending slides. The reference rules are under the installed OpenXcom standard/xcom2 directory. See also [mission notes](original_missions.md).

| Area | Implemented behavior | Check |
| --- | --- | --- |
| Aquanauts | Identity, action credit, promotion quotas, wound leave, daily healing and deployment restrictions | aquanaut_career |
| Defense | 6 by 6 actual facility plan, unfinished rooms omitted, stores piles, eligible personnel, destruction and diversion of away craft | campaign_base_grid, base_raid_target |
| Mission stages | Ship lower decks, artifact site, colony, three T’leth maps. Transfer living units, injuries, carried inventory and loaded rounds. Award the campaign result once. | mission_stages, stage_handoff |
| Rescue | Six deployments with 16 civilians per map. Civilian survival, casualties, alien rank, captures, recovered goods and objectives affect score and national activity. | alien_progression, mission_recovery |
| Tactical state | Movement spends energy. Casualties and wounds reduce morale. Panic can cost a turn. Hold an M.C. Disruptor and choose an action from the hand menu, or hover an alien and use P for control or Shift+P for panic. | molecular_control |
| Endgame | Research T’leth, assign a crew to a ready Leviathan and launch from Mission Control. Destroy all eight final targets. Click or press Space to advance slides, Escape to skip. | campaign_finale, mission_stages |
| Balance | Five difficulties, 36 monthly order cycles per difficulty and 22 deployments, plus 90-day campaign simulations | campaign_balance, campaign_oceans, alien_strategy, campaign_systems |

Run tests with Godot 4.6 and the built extension. Use `godot --headless --path project --script ../tests/campaign_balance.gd` from the project root. Run `python tests/reference_tables.py` for a direct comparison to the installed Windows rules. It compares ten alien equipment tier rows, six numeric fields in 134 deployment groups, 48 ship waves across ten mission types, six base attributes per alien role, and craft fuel and capacity fields. These comparisons passed. The campaign_balance test constructs 3,960 rosters and checks the retaliation gates and artifact limit.

## Reference boundaries

- Progression follows [BattleUnit](https://github.com/OpenXcom/OpenXcom/blob/master/src/Savegame/BattleUnit.cpp#L2100-L2175) and [SavedGame](https://github.com/OpenXcom/OpenXcom/blob/master/src/Savegame/SavedGame.cpp#L1434-L1592). The project uses its own random sequence and tactical event attribution.
- Interior block selection and corridor cutting use the original modules and the dig levels from mapScripts.rul. The layouts use a smaller set of arrangements than OpenXcom. Standable fallback nodes supplement the route files.
- Civilians are vulnerable neutral targets. Independent civilian escape AI, berserk actions, complete morale modifiers and exact molecular-control odds remain open. Panic currently costs a turn. Molecular attacks require personal sight and 25 TU.
- Mission values come from units.rul, items.rul and alienDeployments.rul. Casualty penalties, capture bonuses and scoring on early exits are approximations. The audit does not establish identical monthly funding distributions or an identical research and manufacture economy.
- Endings use the twelve victory or five defeat slides and read captions from the local OpenXcom English language file when available. The original VID playback and ending music are separate work.
- The tests exercise individual systems, generated maps, tactical persistence and the campaign handoff. They do not play a continuous campaign from January through T’leth.

## SWS equipment art

Run Blender in background mode with `tools/blender/items/render_mounts.py` to regenerate the four transparent 512 by 768 icons from the vehicle sculpts. The inventory mount is fixed. The battle hand button retains the weapon-specific firing modes. See sws_controls.
