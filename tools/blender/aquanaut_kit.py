"""Generate and fit reusable dive equipment to the Aquanaut bind pose."""
import argparse
import hashlib
import json
import math
import re
import struct
import subprocess
from pathlib import Path

import numpy as np
from tcr_skin import ROOT, SOURCE, unpack

LIBRARY = Path(__file__).with_name("aquanaut_parts.glb")
VARIANTS = tuple(sorted(p.stem[:-5] for p in SOURCE.glob("tdxcom_*_near.bin")))


PAINT = {  # sRGB swatches, component in the TCR material blend
    "seal": ("102435", 2),
    "ebony": ("152e40", 1),
    "shell": ("158ba6", 1),
    "ceramic": ("88d6da", 1),
    "silver": ("a5bec9", 3),
    "copper": ("c67236", 3),
    "ice": ("67e4fc", 5),
    "amber": ("fdae42", 1),
    "lens": ("064258", 4),
    "gold": ("d4a438", 3),
}


def read(path):
    raw = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, size, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError("Expected a binary glTF 2.0 library")
    obj = json.loads(raw[20:20 + length])
    n, tag = struct.unpack_from("<I4s", raw, 20 + length)
    if tag != b"BIN\0" or n + 28 + length != len(raw) or len(obj["buffers"]) != 1:
        raise ValueError("Expected a single embedded geometry buffer")
    return obj, raw[28 + length:]


def array(doc, data, index):
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    dims = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    dtype = np.dtype(
        {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[acc["componentType"]]
    )
    stride = view.get("byteStride", dims * dtype.itemsize)
    return np.ndarray(
        (acc["count"], dims),
        dtype,
        data,
        view.get("byteOffset", 0) + acc.get("byteOffset", 0),
        (stride, dtype.itemsize),
    )


def rgb(key):
    return np.array(list(bytes.fromhex(PAINT[key][0])), dtype=float) / 255


class Tooling:
    def __init__(self, stem, body, meta, far):
        self.instances = []
        self.far, self.stem, self.meta = far, stem, meta
        self.v = body[0]
        self.scale = meta["neck"][1] / 2.23 if stem.startswith("tdxcom") else 1.0

    def front(self, x, y, back=False):
        d = np.square(self.v[:, 0] - x) + np.square(self.v[:, 1] - y)
        ids = np.argpartition(d, 17)[:18]
        return float((np.min if back else np.max)(self.v[ids, 2]))

    def add(self, name, bone, paint, pos, shape, rot=None, small=False):
        if small and self.far:
            return
        if self.far:
            shape = (
                shape.replace("segs=64", "segs=16")
                .replace("segs=48", "segs=16")
                .replace("segs=36", "segs=12")
                .replace("segs=24", "segs=10")
                .replace("segs=16", "segs=8")
            )
        orient = "" if not rot else f" | rot({rot[0]:g},{rot[1]:g},{rot[2]:g})"
        # Share the same geometry between instances and suit variants.
        # Normalize sub-micron differences when fitting the calf shells.
        recipe = re.sub(r"\d+\.\d{7,}", lambda m: f"{float(m[0]):.7f}", shape + orient)
        self.instances.append((name, bone, paint, pos, recipe))

    def curve(self, name, bone, paint, points, radius, small=False):
        if self.far and small:
            return
        coords = ",".join(f"({x:g},{z:g},{y:g})" for x, y, z in points)
        self.add(name, bone, paint, (0, 0, 0), f"tube([{coords}],r={radius:g},segs=8)")

    def diver(self):
        s = self.scale
        armour = int(self.stem[7])
        land = self.stem.endswith("l")
        mat = ["shell", "ceramic", "gold"][armour]
        trim = "silver" if armour < 2 else "gold"
        if not land and armour == 0:
            # Bronze lock dogs, a soft inner seal and a machined flange follow
            # the original diver's round viewport, leaving the face unobstructed.
            for ro, ri, depth, z, key in [
                (0.353, 0.316, 0.026, 0.206, "ebony"),
                (0.342, 0.316, 0.019, 0.221, trim),
                (0.291, 0.266, 0.021, 0.216, "seal"),
                (0.28, 0.265, 0.012, 0.229, "copper"),
            ]:
                self.add(
                    "bezel",
                    9,
                    key,
                    (0, 2.425 * s, z * s),
                    f"washer({ro * s},{ri * s},{depth * s},segs=48)",
                    (-87.14, 0, 0),
                )
            for i in range(12):
                a = math.radians(i * 30)
                self.add(
                    "stud",
                    9,
                    "amber" if i % 2 else "silver",
                    (
                        0.162 * math.cos(a) * s,
                        (2.425 + 0.162 * math.sin(a)) * s,
                        (0.232 + 0.008 * math.sin(a)) * s,
                    ),
                    "polygon(6,.0085,.012)",
                    (-87, 0, 0),
                    True,
                )
            for side in [-1, 1]:
                for r, h, x, key in [
                    (0.050, 0.024, 0.272, "seal"),
                    (0.046, 0.018, 0.291, trim),
                    (0.035, 0.014, 0.303, "lens"),
                    (0.018, 0.007, 0.312, "ice"),
                ]:
                    self.add(
                        "comm",
                        9,
                        key,
                        (side * x * s, 2.425 * s, -0.017 * s),
                        f"cyl({r},{h},axis=x,segs=24)",
                    )
                self.curve(
                    "brow",
                    9,
                    "ebony",
                    [
                        (side * x * s, y * s, z * s)
                        for x, y, z in [
                            (0.255, 2.438, -0.039),
                            (0.226, 2.506, 0.064),
                            (0.17, 2.561, 0.115),
                            (0.064, 2.612, 0.154),
                            (0.008, 2.618, 0.161),
                        ]
                    ],
                    0.014,
                )
                self.curve(
                    "feed",
                    9,
                    trim,
                    [
                        (side * x * s, y * s, z * s)
                        for x, y, z in [
                            (0.248, 2.399, -0.024),
                            (0.237, 2.36, 0.057),
                            (0.195, 2.324, 0.091),
                            (0.156, 2.294, 0.117),
                            (0.122, 2.277, 0.15),
                        ]
                    ],
                    0.011,
                )
        # Backpack manifold and protected twin cylinders on the basic suit.
        if armour == 0:
            back = self.front(0.068 * s, 1.78 * s, True)
            for side in (-1, 1):
                x = side * 0.073 * s
                for dh in (1.67, 1.90):
                    self.add(
                        "band",
                        0,
                        trim,
                        (x, dh * s, back + 0.059 * s),
                        f"washer({0.153 * s},{0.133 * s},.023,segs=24)",
                    )
                self.add(
                    "bottle",
                    0,
                    mat,
                    (x, 1.789 * s, back + 0.056 * s),
                    f"cyl({0.065 * s},{0.35 * s},segs=24)",
                )
                self.add(
                    "gasrail",
                    0,
                    "ebony",
                    (x, 1.79 * s, back - 0.012),
                    "box(.041,.036,.341) | bevel(vertical,.011,segs=3)",
                )
                for j in range(6):
                    self.add(
                        "gauge",
                        0,
                        "ice" if j < 4 else "amber",
                        (x, (1.743 + j * 0.021) * s, back - 0.032),
                        "box(.029,.007,.009)",
                        small=True,
                    )
        # Articulated shoulder shells, ribbed gauntlets, leg guards and quick releases.
        chest = self.front(0, 1.85 * s)
        self.add(
            "regulator",
            0,
            "ebony",
            (0, 1.85 * s, chest - 0.003),
            "cyl(.097,.075,segs=36)",
            (90, 0, 0),
        )
        for r, z, key in [
            (0.087, 0.035, trim),
            (0.072, 0.050, "seal"),
            (0.060, 0.057, mat),
            (0.046, 0.065, "lens"),
        ]:
            self.add(
                "dial",
                0,
                key,
                (0, 1.868 * s, chest + z),
                f"cyl({r},.026,segs=36)",
                (90, 0, 0),
            )
        for j in range(5):
            self.add(
                "slot",
                0,
                "ice" if j == 2 else "silver",
                (0, 1.868 * s + 0.013 * (j - 2), chest + 0.081),
                f"box({0.056 - abs(j - 2) * 0.006},.006,.006)",
                small=j % 2 != 0,
            )
        # A stepped retaining ring and recessed screw heads around the
        # breathing diaphragm. The radial grip is cut short for the two hoses.
        self.add(
            "valveSeat",
            0,
            "ebony",
            (0, 1.868 * s, chest + 0.071),
            "washer(.129,.101,.009,segs=36)",
            (90, 0, 0),
        )
        for j in range(24):
            t = math.tau * j / 24.0
            dx, dy = math.sin(t), math.cos(t)
            if j % 4 == 0:
                for material, r, z in [(trim, 0.006, 0.057), ("seal", 0.003, 0.061)]:
                    self.add(
                        "seatBolt",
                        0,
                        material,
                        (dx * 0.079, 1.868 * s + dy * 0.079, chest + z),
                        f"cyl({r},.006,segs=16)",
                        (90, 0, 0),
                        True,
                    )
            elif abs(dx) < 0.94:
                self.add(
                    "valveKnurl",
                    0,
                    "ebony",
                    (dx * 0.086, 1.868 * s + dy * 0.086, chest + 0.034),
                    "box(.004,.022,.006)",
                    (0, -math.degrees(t), 0),
                    True,
                )
        for side in [-1, 1]:
            arm, fore, thigh, shin = (1, 3, 5, 7) if side < 0 else (2, 4, 6, 8)
            sx, sy, sz = self.meta["shoulder"]
            ex, ey, ez = self.meta["elbow"]
            kx, ky, kz = self.meta["knee"]
            x = side * sx
            self.add(
                "pauldron",
                arm,
                mat,
                (x, sy - 0.032, sz),
                "sphere(.144,segs=64) | scale(1,.99,.84) | smooth()",
            )
            for l in range(3):
                self.add(
                    "lamella",
                    arm,
                    trim if l == 0 else "ebony",
                    (x + side * 0.020, sy - 0.081 - l * 0.036, sz),
                    f"washer({0.248 - l * 0.007},.207,.018,segs=24)",
                    (0, -side * 14, 0),
                    l == 2,
                )
            self.add(
                "pad",
                arm,
                "ebony",
                (x + side * 0.023, sy - 0.042, sz + 0.126),
                "box(.087,.042,.092) | bevel(vertical,.014,segs=3)",
            )
            for j in [-1, 1]:
                self.add(
                    "rank",
                    arm,
                    "amber",
                    (x + side * 0.023, sy - 0.042 + j * 0.014, sz + 0.148),
                    "box(.059,.009,.010)",
                    (0, side * 13, 0),
                )
            self.curve(
                "regulatorHose",
                0,
                "seal",
                [
                    (side * 0.077, 1.884 * s, chest + 0.011),
                    (side * 0.136, 1.913 * s, chest + 0.032),
                    (side * 0.178, 2.008 * s, 0.12),
                    (side * 0.156, 2.109 * s, 0.122),
                    (side * 0.113, 2.163 * s, 0.077),
                ],
                0.016,
            )
            for j in range(3):
                self.add(
                    "clamp",
                    0,
                    trim,
                    (side * 0.166, 2.02 * s + 0.021 * j, 0.121),
                    "washer(.041,.027,.009,segs=16)",
                    small=True,
                )
            for j in range(5):
                self.add(
                    "cuff",
                    fore,
                    [mat, "seal", trim, "seal", mat][j],
                    (
                        side * (ex + 0.042 + j * 0.005),
                        ey - 0.139 - j * 0.019,
                        ez + 0.026 + j * 0.004,
                    ),
                    f"washer({0.184 - j * 0.004},.134,.021,segs=24)",
                    (11, -side * 14, 0),
                    j in (1, 3),
                )
            self.add(
                "wrist",
                fore,
                "ebony",
                (side * (ex + 0.049), ey - 0.176, ez + 0.104),
                "box(.121,.053,.106) | bevel(vertical,.02,segs=3)",
            )
            # Sealed dive computer with pressure bars, low-air marker and
            # inset dark glass. The outer buttons sit on the thumb side.
            self.add(
                "readout",
                fore,
                "lens",
                (side * (ex + 0.049), ey - 0.176, ez + 0.133),
                "box(.092,.006,.066)",
            )
            for j in range(8):
                height = 0.011 + 0.003 * (j % 4)
                self.add(
                    "pressureBar",
                    fore,
                    "amber" if j < 2 else "ice",
                    (
                        side * (ex + 0.017 + j * 0.009),
                        ey - 0.187 + height * 0.5,
                        ez + 0.138,
                    ),
                    f"box(.004,.003,{height})",
                    small=True,
                )
            for j in range(3):
                self.add(
                    "computerButton",
                    fore,
                    trim,
                    (side * (ex + 0.093), ey - 0.196 + 0.019 * j, ez + 0.137),
                    "cyl(.005,.008,segs=16)",
                    (90, 0, 0),
                    True,
                )
            self.add(
                "kneepad",
                shin,
                mat,
                (side * kx, ky - 0.015, kz + 0.079),
                "sphere(.109,segs=48) | scale(.90,.49,1.09) | smooth()",
            )
            self.add(
                "kneeplate",
                shin,
                "ebony",
                (side * kx, ky - 0.014, kz + 0.126),
                "polygon(6,.055,.016)",
                (90, 0, 0),
            )
            self.add(
                "badge",
                shin,
                trim,
                (side * kx, ky - 0.014, kz + 0.135),
                "washer(.069,.048,.009,segs=16)",
                (90, 0, 0),
            )
            # Fit the boot to the actual calf, which slopes back and out from
            # the knee. Trace a broad curved plate with a flared cuff.
            boot = []
            for y in np.linspace(0.228 * s, 0.48 * s, 8):
                row = self.v[
                    (abs(self.v[:, 1] - y) < 0.021) & (self.v[:, 0] * side > 0.09)
                ]
                mid = 0.5 * (row[:, 0].max() + row[:, 0].min())
                half = 0.5 * np.ptp(row[:, 0])
                fwd = 0.5 * (row[:, 2].max() + row[:, 2].min())
                depth = 0.5 * np.ptp(row[:, 2])
                boot.append(
                    [
                        (
                            float(mid + (half + 0.008) * math.sin(t)),
                            float(fwd + (depth + 0.007) * math.cos(t)),
                            float(y),
                        )
                        for t in np.linspace(-1.23, 1.23, 11)
                    ]
                )
            self.add("shin", shin, mat, (0, 0, 0), f"sheet({boot},t=.012)")
            for j in (0, 2, 6, 7):
                self.curve(
                    "cinch",
                    shin,
                    trim if j in (0, 7) else "ebony",
                    [(x, y, z + 0.006) for x, z, y in boot[j]],
                    0.009 if j in (0, 7) else 0.016,
                    j == 2,
                )
            for j in (2, 6):
                x, z, y = boot[j][5]
                self.add(
                    "quickRelease",
                    shin,
                    "amber" if j == 6 else trim,
                    (x, y, z + 0.016),
                    "box(.061,.022,.027) | bevel(vertical,.008,segs=3)",
                    small=True,
                )
            # Pressure suit belt, curved along the waist. Each pouch carries
            # one actual captive latch instead of four repeated warning LEDs.
            x = side * 0.144 * s
            y = 1.465 * s
            z = self.front(x, y)
            self.add(
                "pouch",
                0,
                "ebony",
                (x, y, z - 0.009),
                "box(.115,.081,.147) | bevel(vertical,.019,segs=3)",
                (0, 0, -side * 17),
            )
            self.add(
                "flap",
                0,
                mat,
                (x + side * 0.009, y + 0.034, z + 0.027),
                "box(.112,.043,.058) | bevel(vertical,.014,segs=3)",
                (0, 0, -side * 17),
            )
            self.add(
                "catch",
                0,
                trim,
                (x + side * 0.014, y + 0.003, z + 0.049),
                "box(.042,.011,.032)",
                (0, 0, -side * 17),
            )
            self.add(
                "thighcell",
                thigh,
                "ebony",
                (side * (kx + 0.045), ky + 0.292, kz + 0.060),
                "box(.089,.135,.190) | bevel(vertical,.025,segs=3)",
                (0, side * 10, 0),
            )
            for j in [0, 1, 2]:
                self.add(
                    "buckle",
                    thigh,
                    trim,
                    (side * (kx + 0.049), ky + 0.242 + j * 0.051, kz + 0.126),
                    "box(.075,.015,.015)",
                    small=True,
                )

    def integrate(self, library, body):
        chunks = [[f] for f in body]
        count = len(self.v)
        doc, blob, nodes = library
        for name, bone, paint, offset, recipe in self.instances:
            key = component_id(recipe)
            if key not in nodes:
                raise ValueError(f"Missing {name} geometry. Regenerate the part library.")
            node = nodes[key]
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                # glTF faces are CCW. Mirroring Z back into sculpt space reverses them.
                v = array(doc, blob, prim["attributes"]["POSITION"]) * [1, 1, -1] + offset
                tri = (
                    array(doc, blob, prim["indices"])
                    .reshape(-1, 3)[:, ::-1]
                    .astype("<u4")
                    + count
                )
                if name in ("pauldron", "kneepad"):
                    # The exporter splits adjacent faces at normal/UV seams.
                    # Rejoin the continuous shell so it takes smooth normals.
                    v, remap = np.unique(v.round(6), axis=0, return_inverse=True)
                    tri = remap.ravel()[tri - count].astype("<u4") + count
                n = len(v)
                col = np.empty((n, 4), np.uint8)
                col[:, :3] = np.round(255 * rgb(paint) ** 1.1)
                col[:, 3] = 245
                mat = np.zeros((n, 8), np.uint8)
                mat[:, PAINT[paint][1]] = 255
                bones = np.zeros((n, 4), np.uint8)
                bones[:, 0] = bone
                weights = np.zeros((n, 4), np.uint8)
                weights[:, 0] = 255
                for chunk, f in zip(chunks, [v, col, mat, bones, weights, tri]):
                    chunk.append(f)
                count += n
        body[:] = [np.concatenate(c) for c in chunks]

        return len(self.instances)


def component_id(recipe):
    return "part_" + hashlib.sha256(recipe.encode("ascii")).hexdigest()[:20]


def library(file=LIBRARY):
    doc, blob = read(file)
    nodes = {node["name"]: node for node in doc["nodes"]}
    if len(nodes) != len(doc["nodes"]) or any(set(n) != {"mesh", "name"} for n in nodes.values()):
        raise ValueError("Expected unique mesh nodes with baked transforms")
    return doc, blob, nodes


def rebuild(exe):
    """Rebuild the geometry catalogue locally after editing a shape recipe."""
    recipes = {}
    for key in VARIANTS:
        for lod in ("near", "far"):
            meta, data = unpack(SOURCE / f"{key}_{lod}.bin")
            kit = Tooling(key, data[0], meta, lod == "far")
            kit.diver()
            for *_, recipe in kit.instances:
                recipes[component_id(recipe)] = recipe
    out = ROOT / "cache" / "aquanaut"
    out.mkdir(parents=True, exist_ok=True)
    source = out / "aquanaut_parts.pipe"
    model = out / LIBRARY.name
    source.write_text("".join(f"{k} = {v}\n" for k, v in sorted(recipes.items())), encoding="ascii")
    result = subprocess.run([str(exe), "eval", "--scene", "--out", str(model), str(source)],
                            capture_output=True, text=True, timeout=180)
    if result.returncode or "WT=FAIL" in result.stdout:
        raise RuntimeError(result.stderr[:500] + result.stdout[:500])
    if set(library(model)[2]) != set(recipes):
        raise ValueError("Incomplete equipment library")
    print(f"Built {len(recipes)} unique parts in {model}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rattle", type=Path)
    rebuild(parser.parse_args().rattle)
