#pragma once

#include <cstdint>
#include <vector>

namespace tftd {

// The Triton, our submarine, modelled after its painting and the plan of its map. x to starboard, y up, z to the bow; two
// units to a tile, with the origin at the first corner of its map blocks. The cabin is open at the top: the roof is a part
// of its own, for the level above.
struct TritonMesh {
    std::vector<float> pos, nrm;
    std::vector<uint8_t> col; // material (triton.gdshader), ambient occlusion, 0, 255
    std::vector<uint32_t> idx;
};

enum class TritonPart { HULL, ROOF, DOOR_A, DOOR_B };

TritonMesh build_triton(TritonPart part);

} // namespace tftd
