#pragma once

#include "game/pathfinder.h"

#include <godot_cpp/variant/vector3i.hpp>

#include <cstdint>
#include <vector>

namespace godot { class TftdMapNode; }
namespace tftd {

// Opens doors that units walk through, and closes the sliding ones again. An open door is another MCD record in its
// place (alt_mcd), so sight, shots and meshes follow by themselves.
class DoorKeeper {
    friend class godot::TftdMapNode;
public:
    static bool is_closed_door(const std::vector<ResolvedMcd> &mcd, uint16_t index);

    // The open record stays in the frame's slot but occupies the perpendicular edge.
    static bool swung(const std::vector<ResolvedMcd> &mcd, uint16_t index, bool north_frame);
    static std::vector<godot::Vector3i> close_for_step(
        MapData &map, const std::vector<ResolvedMcd> &mcd,
        const godot::Vector3i &from, const godot::Vector3i &to, int unit_size);

    // TU for going through, on top of the ground; 0 if no closed door is in the way of this step of one tile.
    static int crossing_cost(
        const MapData &map,
        const std::vector<ResolvedMcd> &mcd,
        const godot::Vector3i &from,
        const godot::Vector3i &to
    );

    // Both return the tiles that changed.
    std::vector<godot::Vector3i> open_for_step(
        MapData &map,
        const std::vector<ResolvedMcd> &mcd,
        const godot::Vector3i &from,
        const godot::Vector3i &to,
        int unit_size = 1
    );

    std::vector<godot::Vector3i> close_all(
        MapData &map,
        const std::vector<ResolvedMcd> &mcd,
        const OccupiedSet &living_units
    );

    void clear();

    bool opened_sliding = false; // the last open_for_step(): a sliding door (a craft's or a sub's) moved, not a hinged one

private:
    struct OpenLeaf {
        int x = 0;
        int y = 0;
        int z = 0;
        bool north = false;
        uint16_t closed_index = 0;
        uint16_t open_index = 0;
    };

    struct OpenDoor {
        std::vector<OpenLeaf> leaves;
    };

    std::vector<OpenDoor> _open_doors;
};

} // namespace tftd
