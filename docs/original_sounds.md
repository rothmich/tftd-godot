# Sounds of the original's inventory and reloading

Worked out from the player's own decompile (kept outside this project), for behaviour only. Sound numbers are the
battle set's (`sample_entry()` in `src/loaders/tftd_sound.h`: 0 to 47 are `SAMPLE.CAT` entries 0 to 47 under water and
49 to 96 on land).

1. Every battle sound goes through one routine (TACTICAL `00031880`: sound in EAX, loudness 0x3f, pan in EBX, 0xa0
   the middle of the 320-pixel screen), which hands it to the sound driver (`000507da`).
2. The inventory's drop routine (`00032aa0`) plays two sounds, panned by the pointer's x on the screen:
   - **45**, a clip put on the weapon in a hand: loaded, 15 time units (fewer: "not enough time units", no sound).
   - **44**, any other item put down in a container or on the ground, after its time units (the cost table at
     `000727d4`) are paid.
3. Unloading (`000337e0`, 8 time units, the weapon to the right hand and the clip to the left) is silent, and so is
   taking an item up.
4. The battle screen has no reload of its own: a clip is loaded only in the inventory.
5. An alien loads a clip it carries into its empty weapon on its own (`00018a90`, called at the start of the alien's
   turn from `000366a0` and by the alien's own choices of action, `000176f0`, `00019210` and `0001a130`): 15 time
   units (only with more than 14 left), the empty clip thrown away (`00018bd0`), and no sound: of the 17 calls of
   the sound routine none is in these, and only `00032aa0` plays 44 or 45.

In this project: `TftdMapNode::inventory_move` plays 45 for a load and 44 for any other move
(`src/bridge/tftd_map_items.cpp`), heard where the camera is; the aliens' reload at the start of their turn stays
silent. Checked in `tests/sounds.gd` (part 6).
