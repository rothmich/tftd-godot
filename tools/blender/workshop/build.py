"""Stage geometry inside Blender or bake a selection with standalone Python."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fleet
import alien_fleet
import alien_fleet_w2
import alien_fleet_w3
import alien_fleet_w4
import alien_fleet_w5
import harbour
import interiors
import ruins
import worker
import pipes_scenery
import pyramid_scenery
import triton_bulkheads
from aaa_forge import pack_aaa_glb

FAMILIES = {m.__name__: m.RECIPES for m in (
    fleet, alien_fleet, alien_fleet_w2, alien_fleet_w3, alien_fleet_w4, alien_fleet_w5,
    worker, harbour, interiors, ruins, pipes_scenery, pyramid_scenery, triton_bulkheads,
)}
RECIPES = {k: v for bank in FAMILIES.values() for k, v in bank.items()}
if len(RECIPES) != sum(map(len, FAMILIES.values())):
    raise ValueError("A model has more than one recipe")


def parse(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["list", "stage", "bake"])
    parser.add_argument("selection", nargs="*", help="model keys, family names or all")
    options = parser.parse_args(args)
    if options.action != "list" and not options.selection:
        parser.error("Choose at least one model, a family, or all")
    keys = {}
    for name in options.selection:
        if name == "all":
            keys.update(RECIPES)
        elif name in FAMILIES:
            keys.update(FAMILIES[name])
        elif name in RECIPES:
            keys[name] = RECIPES[name]
        else:
            parser.error(f"Unknown model or family {name!r}. Use list to see the available keys.")
    return options.action, keys


def main(args):
    action, keys = parse(args)
    if action == "list":
        for family, items in FAMILIES.items():
            print(family, *items)
        return
    for key, (generate, scale, seed) in keys.items():
        print(action, key, flush=True)
        if action == "stage":
            generate()
            continue

        mode, hull = "single_hull", key
        if key in fleet.RECIPES:
            mode, hull = "replace_hull_in_original", key.removeprefix("Craft_") + "_hull"
        elif key in worker.RECIPES:
            mode = "multi_node"
        pack_aaa_glb(key, world_scale=scale, seed=seed, preserve_graph=mode, hull_mesh_name=hull)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
