# Local character models in battle

Rebuild the native extension, import the project and launch the game as usual.
On first use the character loader looks for a complete pair of locally generated
TCR1 meshes. The file names match the installed ones, for example
`aqua_near.bin` and `aqua_far.bin`. Restart the game after rebuilding models.

| Character | Automatic directory relative to the repository |
| --- | --- |
| Aquanauts | `cache/aquanaut` |
| Aquatoid | `cache/aquatoid` |
| Other species | `cache/fauna-detail` |

A near file in `cache/creatures` takes precedence for that character. You can
set `TFTD_CREATURE_DIR` to an absolute directory containing pairs to review a
different collection. Set it to `stock` to skip lookup entirely. No local
exports are required. Use trusted local builds. This change contains no generated
models and makes no downloads.

The installed meshes still determine the physical rig, body extents and
equipment offsets. The renderer accepts the local meshes together after
checking each file against its own installed distance. Joint metadata, piece
count and slot order must match. The loader bounds file and payload lengths,
coordinates, counts and face indices, and checks bone indices and weight sums
on skinned pieces. Incomplete or rejected pairs keep both installed meshes.
The additional meshes can increase first-load cost and geometry drawn per frame.
The checks cannot detect every visual flaw, such as an attachment clipping
through a suit during an animation.

## Regression check

Run `python tests/creature_preview.py --godot /path/to/godot` from the checkout
after building and importing. The test uses temporary models, compares both
distances in real Godot units, and checks palm offsets and body extents against
stock. It also exercises automatic lookup in a private project copy, explicit
selection, missing files and malformed inputs. No campaign resources are needed.
