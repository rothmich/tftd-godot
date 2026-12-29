#!/usr/bin/env python3
"""Split defence roof assemblies onto the runtime Spin_turret pivot, then optionally rebake them.

The source .npz stages and original GLBs are caller-supplied build inputs. They are never edited.
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import sys
from pathlib import Path

import numpy as np

ROOMS = {
    "Gauss_Defences": (("g_turret_", "g_tur_hz_", "g_tur_vis_", "R_hull_vent_louvre_", "R_gauss_barrel_array_", "g_rail_", "g_plasma_", "g_bcoil_", "g_bglow_", "g_muz_"), (0.0, 5.1, 0.0), 0.45, 0xAAA10101),
    "Sonic_Defences": (("R_sonic_dish_turret_", "sa_top_gl_", "hn_drv_", "hn_bell_", "hn_glow_", "hn_rg_", "hn_rim_", "sa_str_"), (0.0, 4.66, 0.0), 0.45, 0xAAA10102),
    "PWT_Defences": (("pd_bs_", "pd_hz_", "pd_hsg_", "R_sonar_dome_ring_", "pd_lns_", "pd_mst_", "pd_ball_", "pd_bcn_", "pd_yrd_"), (0.8, 4.7, 0.8), 0.45, 0xAAA10103),
    "Torpedo_Defences": (("tl_mnt_", "tl_mhz_", "tl_trn_", "tl_pin_", "R_torpedo_tube_bank_", "tl_tb_", "tl_bd_", "tl_cap_", "tl_bk_", "tl_ram_"), (0.0, 4.68, 0.0), 0.45, 0xAAA10104),
}


def prepare(key: str, source: Path, target: Path) -> int:
    prefixes, pivot_tuple, _scale, _seed = ROOMS[key]
    with np.load(source, allow_pickle=False) as archive:
        meta = json.loads(str(archive["meta"]))
        arrays = {name: archive[name].copy() for name in archive.files if name != "meta"}
    pivot = np.asarray(pivot_tuple, dtype=np.float32)
    selected = [i for i, part in enumerate(meta["parts"])
                if part.get("node") == "Shell_Roof" and str(part.get("name", "")).startswith(prefixes)]
    if not selected:
        raise ValueError(f"{source}: expected original Shell_Roof parts, none matched")
    for index in selected:
        meta["parts"][index]["node"] = "Spin_turret"
        meta["parts"][index]["pivot_gltf"] = [float(v) for v in pivot]
        arrays[f"p{index}"] -= pivot  # local glTF POSITION; keep w* world-space for AO and bounds
    arrays["meta"] = np.asarray(json.dumps(meta, separators=(",", ":")))
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(target, **arrays)
    return len(selected)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-dir", required=True, type=Path, help="input directory with the four original .npz stages")
    parser.add_argument("--source-model-dir", required=True, type=Path, help="input directory with the four original room GLBs")
    parser.add_argument("--output-root", required=True, type=Path, help="destination root; stage/ and models/ are written below")
    parser.add_argument("--forge-dir", type=Path, help="directory containing aaa_forge.py and sibling packer modules; omit to prepare stages only")
    parser.add_argument("--no-bc7", action="store_true", help="skip the optional BC7 sidecar encode")
    args = parser.parse_args()
    args.stage_dir = args.stage_dir.resolve()
    args.source_model_dir = args.source_model_dir.resolve()
    args.output_root = args.output_root.resolve()
    args.forge_dir = args.forge_dir.resolve() if args.forge_dir else None
    for label, path in (("stage-dir", args.stage_dir), ("source-model-dir", args.source_model_dir)):
        if not path.is_dir():
            parser.error(f"{label} is not a directory: {path}")
    if args.forge_dir and not (args.forge_dir / "aaa_forge.py").is_file():
        parser.error(f"forge-dir must contain aaa_forge.py: {args.forge_dir}")

    if args.output_root.exists() and any(args.output_root.iterdir()):
        parser.error("use a fresh output folder to avoid overwriting source files or prior exports")
    output_stage = args.output_root / "stage"
    for key in ROOMS:
        source_stage = args.stage_dir / f"{key}.npz"
        source_glb = args.source_model_dir / f"{key}.glb"
        if not source_stage.is_file() or not source_glb.is_file():
            parser.error(f"missing source inputs for {key}: stage={source_stage.is_file()}, glb={source_glb.is_file()}")
        count = prepare(key, source_stage, output_stage / source_stage.name)
        print(f"prepared {key}: {count} named parts -> Spin_turret")

    if args.forge_dir:
        sys.path.insert(0, str(args.forge_dir))
        forge = importlib.import_module("aaa_forge")
        if "save_bc7" not in inspect.signature(forge.pack_aaa_glb).parameters:
            parser.error("this packer lacks the required preserve_nodes export API")
        root = args.output_root.parents[2] if len(args.output_root.parents) >= 3 else args.output_root.parent
        forge.ROOT = root
        forge.CACHE = root / "cache"
        forge.AAA_ROOT = args.output_root
        forge.MACHINED = args.output_root / "machined"
        forge.STAGE_DIR = output_stage
        forge.BLEND_DIR = args.output_root / "blend"
        forge.MODELS_DIR = args.output_root / "models"
        forge.TEX_DIR = args.output_root / "textures"
        forge.META_DIR = args.output_root / "meta"
        forge.RENDERS_DIR = args.output_root / "renders"
        for key, (_prefixes, _pivot, scale, seed) in ROOMS.items():
            report = forge.pack_aaa_glb(
                key, original_glb=args.source_model_dir / f"{key}.glb", world_scale=scale,
                seed=seed, preserve_graph="preserve_nodes", save_bc7=not args.no_bc7,
            )
            print(f"packed {key}: {report['size_mb']} MB, {report['triangles']:,} triangles, {report['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
