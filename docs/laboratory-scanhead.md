# Laboratory scan-head detail

The Laboratory scanner now has a layered optical bezel, eight rangefinder
windows, status indicators and a protected service conduit. The detail stays
on the existing scanner. It does not move the scanner head, change table
clearance, alter staff placements or add an object the room controller must
find.

The improved scanner is the default in `build_rooms.py`. Pass `lab-stock` to
rebuild the original scanner for comparison. Other room generators are
unchanged. `lab-close` renders a focused view of the scanner using the same
camera and lighting rig for either version.

Build both meshes and matched renders from the repository root:

```powershell
$root = (Get-Location).Path
$stock = Join-Path $root 'cache/laboratory-stock'
$detail = Join-Path $root 'cache/laboratory-detailed'
$godot = 'C:/path/to/Godot_v4.6.3-stable_win64_console.exe'

blender -b --factory-startup --python-exit-code 1 -P tools/blender/base/build_rooms.py -- $stock Laboratory people=0 lab-stock lab-close samples=32
blender -b --factory-startup --python-exit-code 1 -P tools/blender/base/build_rooms.py -- $detail Laboratory people=0 lab-close samples=32 stamp=lab_scan_detail_v2
python tools/blender/base/test_laboratory_detail.py $stock/models/Laboratory.glb $detail/models/Laboratory.glb --godot $godot
```

`test_laboratory_detail.py` makes isolated project copies and tests stock and
detail exports in fresh Godot processes. The existing `tests/base3d_lab.gd`
checks group anchors, connecting doors, staff count and placements, table
interactions and syncing. The new `tests/base3d_lab_detail.gd` checks the
eight required room and interaction anchors and confirms the default GLB adds
triangles. The wrapper runs a negative control with stock supplied as the
detail model and expects Godot to reject it. It also checks the generated
staff spot data matches across the two builds after excluding the triangle count.

`stamp=TEXT` writes `models/stamp.txt` for callers that track whether generated
model sets are refreshed. This room model does not use the icon render stamp.
Generated GLBs and spot files remain in ignored cache folders. The changes include only sources and tests.
