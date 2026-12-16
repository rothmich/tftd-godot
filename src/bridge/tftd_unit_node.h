#pragma once

#include "loaders/tftd_formats.h"

#include <array>
#include <godot_cpp/classes/image_texture.hpp>
#include <godot_cpp/classes/node3d.hpp>
#include <godot_cpp/classes/sprite3d.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <godot_cpp/variant/vector3i.hpp>
#include <vector>

namespace godot {

class TftdUnitNode : public Node3D {
    GDCLASS(TftdUnitNode, Node3D)

private:
    Sprite3D *_sprite = nullptr;
    std::array<Ref<ImageTexture>, 8> _dir_textures;
    int _facing = 4; // 0=N .. 7=NW
    int _last_display_dir = -1;
    Vector3i _grid_pos = Vector3i(0, 0, 0);

    std::array<std::array<Ref<ImageTexture>, 8>, 8> _walk_textures; // [dir][phase]
    int _faction = 0; // 0 = X-COM, 1 = Alien
    int _tu = 60;
    int _max_tu = 60;
    int _health = 40;
    int _max_health = 40;

    std::array<Ref<ImageTexture>, 3> _death_textures;
    bool _is_aquatoid = false;
    int _armor = 12;
    int _firing_accuracy = 65;
    int _reactions = 45;
    bool _dying = false;
    bool _dead = false;
    float _death_timer = 0.0f;

    std::vector<Vector3i> _path_tiles;
    std::vector<int> _path_costs;
    std::vector<Vector3> _path_world;
    size_t _path_idx = 0;
    float _step_progress = 0.0f;
    bool _moving = false;
    Vector3 _last_cam_pos = Vector3(10.0f, 12.0f, 24.0f);
    int _last_display_phase = -1;

protected:
    static void _bind_methods();

public:
    TftdUnitNode() = default;
    ~TftdUnitNode() override = default;

    void setup_from_sprites(
        const std::vector<tftd::Sprite32x40> &sprites,
        const Vector3i &grid_pos,
        int facing,
        bool aquatoid = false
    );

    void _process(double delta) override;

    void set_stats(int faction, int max_tu, int max_health);
    int get_faction() const { return _faction; }
    int get_tu() const { return _tu; }
    int get_max_tu() const { return _max_tu; }
    int get_health() const { return _health; }
    int get_max_health() const { return _max_health; }
    void spend_tu(int amount);
    void reset_tu();

    // TUs are spent as each step completes, so a cancelled walk only costs what was walked.
    void start_path(const std::vector<Vector3i> &tiles, const std::vector<Vector3> &world_pts, const std::vector<int> &costs);
    void cancel_path();
    bool next_tile(Vector3i &out) const;
    void set_grid_pos(const Vector3i &pos) { _grid_pos = pos; }
    bool is_aquatoid() const { return _is_aquatoid; }
    bool is_alive() const { return !_dead && !_dying && _health > 0; }
    int get_armor() const { return _armor; }
    int get_firing_accuracy() const { return _firing_accuracy; }
    void set_reactions(int r) { _reactions = r; }
    int get_reactions() const { return _reactions; }
    float reaction_score() const { return static_cast<float>(_reactions) * _tu / (_max_tu > 0 ? _max_tu : 1); }
    void take_damage(int raw_damage);
    bool is_moving() const { return _moving; }

    void set_facing(int dir);
    int get_facing() const { return _facing; }
    Vector3i get_grid_pos() const { return _grid_pos; }

    void update_billboard(const Vector3 &camera_world_pos);
};

} // namespace godot
