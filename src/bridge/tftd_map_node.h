#pragma once

#include "game/items.h"
#include <deque>
#include <map>
#include <memory>
#include <unordered_map>

#include "bridge/tftd_unit_node.h"
#include "game/battlefield.h"
#include "game/doors.h"
#include "game/line_of_sight.h"
#include "game/pathfinder.h"
#include "game/terrain_damage.h"
#include "loaders/tftd_formats.h"
#include "mesh/item_model_builder.h"
#include "mesh/tile_shape.h"

#include <godot_cpp/classes/array_mesh.hpp>
#include <godot_cpp/classes/audio_stream_player3d.hpp>
#include <godot_cpp/classes/audio_stream_wav.hpp>
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/classes/material.hpp>
#include <godot_cpp/classes/image_texture.hpp>
#include <godot_cpp/classes/mesh_instance3d.hpp>
#include <godot_cpp/classes/node3d.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_color_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector2_array.hpp>
#include <godot_cpp/variant/packed_string_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/packed_vector4_array.hpp>
#include <godot_cpp/variant/string.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <godot_cpp/variant/vector3i.hpp>
#include <string>
#include <vector>

namespace godot {

class TftdMapNode : public Node3D {
    GDCLASS(TftdMapNode, Node3D)

private:
    std::string _tftd_root;
    int _depth = 1; // 0: on land
    std::vector<AudioStreamPlayer3D *> _sfx_pool;
    size_t _sfx_cursor = 0;
    bool _sound_enhanced = true;
    void ensure_battle_bus() const;
    tftd::Palette _palette{};
    std::vector<tftd::BigPicture> _bigobs;
    // Items (tftd_map_items.cpp): what kinds there are, every item in the battle, the shots of the weapons in hand.
    std::vector<tftd::ItemType> _item_types;
    std::vector<tftd::Item> _items;
    // Light (tftd_map_light.cpp): a shade for every tile, 0 bright .. 16 dark, the terrain's and the units' layers.
    int _battle_minutes = 12 * 60; // local time when the craft landed
    std::vector<uint8_t> _terrain_light;
    std::vector<uint8_t> _unit_light;
    void stamp_light(std::vector<uint8_t> &layer, int cx, int cy) const;
    bool hidden_by_dark(const TftdUnitNode *viewer, const Vector3i &tile) const;
    bool squad_sees(const std::vector<tftd::UnitVoxelBox> &boxes, const tftd::UnitVoxelBox &target) const;
    // Glow (tftd_map_glow.cpp): alien gear, screens and lamps that shine, by MCD index; for the eye only.
    struct PartGlow { Color colour; float strength = 0.0f; int kind = 0; bool light = false; };
    std::vector<PartGlow> _part_glow;
    void make_glow(const std::vector<tftd::Sprite32x40> &sprites);
public:
    Array get_glow_sources() const;
    Array get_part_glow_materials(int part) const;
private:
    std::deque<tftd::WeaponType> _item_weapons;
    std::deque<std::string> _item_weapon_names;
    std::unordered_map<int, const tftd::WeaponType *> _item_weapon_of; // weapon type * 256 + ammo type
    bool load_items();
    bool ensure_bigobs();
    void give_kit(TftdUnitNode *unit);
    int new_item(int type, TftdUnitNode *owner, int container, int x, int y, const Vector3i &tile);
    int weapon_item(const TftdUnitNode *unit) const; // in hand, the right one first; -1: none
    int item_at(const TftdUnitNode *unit, int container, int x, int y, int ignore = -1) const;
    bool item_fits(const TftdUnitNode *unit, int item, int container, int x, int y) const;
    void set_item_place(int item, TftdUnitNode *owner, int container, int x, int y, const Vector3i &tile);
    const tftd::WeaponType *item_weapon(int weapon, int ammo);
    void sync_unit_weapon(TftdUnitNode *unit);
    void use_round(TftdUnitNode *unit);
    bool reload(TftdUnitNode *unit, bool pay);
    void _on_unit_died(TftdUnitNode *unit);
    Dictionary item_info(int item) const;
    std::unordered_map<Vector3i, MeshInstance3D *, tftd::Vec3iHash> _ground_item_nodes; // what is drawn lying on each tile
public:
    void refresh_ground_items();
    Ref<ArrayMesh> get_item_type_mesh(int type);
private:
    void show_ground_items(); // by the fog
    void grenade_goes_off(int item);
    void grenades_at_turn_end();
    void proximity_check(TftdUnitNode *unit, const Vector3i &tile);
    Vector3i landing_tile(Vector3i tile) const;
    tftd::MapData _map_data;
    std::vector<tftd::ResolvedMcd> _mcd_table;
    tftd::DamageModifiers _damage_modifiers; // read with the terrain
    std::vector<Node3D *> _level_roots;
    tftd::Battlefield _field; // where the units start, empty for a single map block
    void show_map(const String &tftd_root, const std::vector<std::string> &sets, tftd::MapData &&map, int depth, const String &map_name);
    void spawn_squads(const std::vector<Vector3i> &xcom, const std::vector<Vector3i> &aliens, int count);
    String _alien_race = "AQUA";
    String _squad_craft = "TRITON"; // which of the squad's craft: the name of its map file
    String _craft_model = "triton"; // or the name of a file in res://meshes/craft, without .bin
    String _xcom_armour = "TDXCOM_0";
    int _squads = -1; // sent out so far, less one
    std::vector<TftdUnitNode *> _units;
    struct AlienSight {
        bool in_view = false;
        int last_round = 0;
    };
    std::vector<AlienSight> _alien_sight; // same indices as _units, cleared on map load
    int _visible_level = 0;
    TftdUnitNode *_selected_unit = nullptr;
    int _turn_number = 1;
    std::map<Vector3i, int> _fires; // rounds remaining, in stable spread order
    std::map<Vector3i, int> _smoke;
    Dictionary smoke_tiles() const;
    void advance_fires();
    void expose_to_fire(TftdUnitNode *unit, bool round_start);
    void ignite(const Vector3i &tile, int power, bool phosphor);
    Dictionary fire_tiles() const;
    int _active_faction = 0; // 0 = X-COM, 1 = Alien, 2 = Civilian

    std::vector<tftd::LoftSlice> _loftemps;
    std::vector<tftd::TileShape> _tile_shapes; // what is drawn, by MCD index
    std::vector<std::pair<Vector3i, Node3D *>> _bubble_columns;
    void add_bubble_columns();
    int _sprite_count = 0;
    int _chunks_x = 0;
    int _chunks_y = 0;
    std::vector<MeshInstance3D *> _chunk_meshes; // (level * _chunks_y + cy) * _chunks_x + cx
    // Terrain parts modelled in Blender (tools/blender/terrain), by MCD index; their instances, by chunk.
    std::vector<std::string> _mcd_names;      // "UINT1_05": set and record
    std::vector<Ref<ArrayMesh>> _part_models; // empty where the part is drawn from its picture
    std::vector<float> _part_lift;
    Ref<Texture2D> _grain_bumps, _grain_shine; // the metal's grain on every model            // how far a model is raised: a flat one onto the floor's surface
    std::vector<Node3D *> _chunk_models;      // as _chunk_meshes
    // A docked craft reuses the battle meshes, grouped by their base-map damage records.
    struct DockPiece { Ref<Mesh> mesh; Transform3D transform; };
    struct DockCell { int slot; uint16_t part; std::vector<DockPiece> pieces; };
    std::unordered_map<size_t, DockCell> _dock_cells;
    static TftdMapNode *craft_map(const String &tftd_root, const String &craft);
    void load_docked_tritons();
    void load_terrain_models();
    void place_chunk_models(int cx, int cy, int level);
    void show_terrain_models(); // a model shows once its tile has been seen
    Ref<ShaderMaterial> _terrain_mat;
    bool _textures_enhanced = true;
    float _wear = 0.65f; // how worn the alien subs' models look (shaders/terrain_worn.gdshader): 0 plain .. 1
    void apply_wear() const; // the shader's global strength: _wear, or none with the original pictures
    Ref<Image> _tops_image; // per tile: the picture on its level top, see show_tops
    Ref<ImageTexture> _tops_texture;
    void make_tile_art(const std::vector<tftd::Sprite32x40> &sprites, const std::vector<std::string> &set_of_sprite);
    void show_tops(int x0, int y0, int x1, int y1, int level);
    void apply_terrain_shader();
    Ref<Image> _fog_image;
    Ref<ImageTexture> _fog_texture;
    std::vector<size_t> _craft_fog; // cells of the Triton, which the player always sees in full
    MeshInstance3D *_craft_doors[2] = {nullptr, nullptr};
    std::vector<tftd::TileShape> _craft_shapes; // "original": what the craft's tiles looked like before they were hidden
    std::vector<tftd::Sprite32x40> _craft_art;  // and the picture of each of its parts
    MeshInstance3D *_craft_levels[2] = {nullptr, nullptr};
    void keep_craft_art(const std::vector<tftd::Sprite32x40> &sprites);
    void show_original_craft();
    bool _craft_fit_told = false;
    bool _model_only = false; // build_craft_model's map: shown for its models only, no sounds or bubbles
    bool _model_pictures = false; // and build_uso_model's: the parts that have no model drawn from their pictures, as the battle does
    bool _no_redraw = false; // a live sub's map (TftdUsoTarget): what breaks is redrawn by its owner, only where it shows
    static Node3D *join_models(TftdMapNode *map, const String &name); // the map's pieces in one mesh, the map freed
public:
    // The pieces of a model-only map, taken out to be joined (tftd_map_craft.cpp; also tftd_uso_target.cpp).
    struct JoinPart { Ref<Mesh> mesh; Transform3D at; Vector3i tile; bool pictures; };
    static void add_join_parts(Node3D *level, Node3D *child, bool pictures, std::vector<JoinPart> &parts, AABB *box, int &pieces);
    static Ref<ArrayMesh> join_parts(const std::vector<JoinPart> &parts, const Vector3 &middle, const Ref<ShaderMaterial> &pictures,
        std::vector<std::pair<String, Ref<Material>>> &paints);
    struct JoinSurface { PackedVector3Array v, n; PackedVector2Array uv; PackedColorArray col; PackedInt32Array idx; };
    static JoinSurface read_surface(const Ref<Mesh> &mesh, int surface);
    static const JoinSurface &kept_surface(const Ref<Mesh> &mesh, int surface);
    static void clear_kept_surfaces();
    friend class TftdUsoTarget;
private:
    String _alien_sub; // the alien sub's type for the next battlefield (a crash site's); "" any, as the game picks
    std::vector<uint8_t> _craft_roles; // "generated": what each craft part is by the rules (tftd::CraftRole)
    std::vector<std::vector<uint8_t>> _craft_big; // the craft parts' pictures, enlarged
    static constexpr int KNEEL_TU = 4, STAND_UP_TU = 8, STAND_BUTTON_TU = 6; // standing up for a walk costs 8, by the button 6, as in the game
    bool is_craft_part(uint16_t part) const { return part && part >= _field.triton_first && part <= _field.triton_last; }
    void hide_craft_tiles();
    void add_craft();
    void show_craft_doors(bool at_once);
    std::vector<uint8_t> _fog; // what X-COM knows of each tile's floor: 0 unseen, 128 seen before, 255 seen in the last look
    std::vector<uint8_t> _seen; // the original's seen bits of each tile (tftd::SEEN_*), which fog_tex shows
    void upload_fog();
    bool part_seen(const Vector3i &tile, int slot, uint16_t part) const; // slot 0 floor, 1 west, 2 north, 3 object

    std::vector<tftd::UnitVoxelBox> unit_boxes() const;
    int ground_height(const Vector3i &tile, int size) const;
    tftd::Pathfinder pathfinder_for(const TftdUnitNode *unit) const;
    Vector3 world_pos_of(const TftdUnitNode *unit, const Vector3i &tile) const; // the middle of all its tiles
    bool find_room(const TftdUnitNode *unit, Vector3i &tile) const;
    void place_unit(TftdUnitNode *unit); // adds it to the battle
    // Where the last shot struck a body, as the game keeps it: 0 head, 1 body, 2 legs; 0 front, 1 right, 2 rear, 3 left.
    int _hit_band = 1, _hit_side = 0;
    void hurt(TftdUnitNode *victim, int damage, const TftdUnitNode *attacker, bool by_hand, const Vector3 *blast, int damage_type);
    // For a falling body on `from`: bit k = direction k, 0 = N .. 7 = NW. open: room to fall; otherwise: bodies lie there.
    int directions_around(const Vector3i &from, bool open) const;
    void prepare_death(TftdUnitNode *victim);
    float bush_height(const Vector3i &tile) const;
    bool drawn_solid(const Vector3 &at) const;
    // A direct hit of `damage` (after the modifier) on one part; delay: until it is seen. Its blasts go off too.
    bool damage_terrain(const Vector3i &tile, int part, int damage, int modifier_pct, float delay, const TftdUnitNode *attacker = nullptr);
    int terrain_modifier(int damage_type, const Vector3i &tile, int part) const;
    void explode(const Vector3i &center, const tftd::WeaponType &weapon, const TftdUnitNode *attacker, float delay, Dictionary &res);
    void blasts(std::vector<tftd::SecondaryBlast> queue, int radius, int damage_type, const TftdUnitNode *attacker, float delay, Dictionary &res);
    Vector3 drawn_hit(const tftd::VoxelHit &hit, const std::vector<tftd::UnitVoxelBox> &boxes, const Vector3i &from) const;
    void _on_unit_fallen();
    int unit_index(const TftdUnitNode *unit) const;
    bool find_aim_point(const std::vector<tftd::UnitVoxelBox> &boxes, int shooter, const Vector3i &tile, Vector3i &aim) const;
    Dictionary execute_shot(TftdUnitNode *shooter, const Vector3i &target_tile, bool aimed, int burst_index = -1, bool force_fire = false);
    int adjusted_accuracy(TftdUnitNode *shooter, int accuracy) const;
    Dictionary execute_launch(TftdUnitNode *shooter, const std::vector<Vector3i> &way);
    Dictionary execute_strike(TftdUnitNode *attacker, const Vector3i &target_tile);
    bool check_reaction_fire(TftdUnitNode *mover);
    bool sees_any_enemy(TftdUnitNode *unit) const;
    bool _mover_saw_enemy = false; // did the walking unit see an enemy before it set off?
    // The rude gesture at an alien a person of the squad sees for the first time (tftd_map_gesture.cpp).
    int _battle_seed = 0;
    int _debug_gesture = -1; // -1: about one time in four; 0: never; 1: every time (tests, pictures)
    void note_new_sightings();
    void set_debug_gesture(int mode); // 1 also makes everybody forget the aliens he has seen
    static void bind_gesture_methods();
    void chunks_around(const Vector3i &tile, std::vector<int32_t> &out) const;
    void rebuild_chunks(const PackedInt32Array &chunks);
    void show_broken(const std::vector<Vector3i> &tiles, float delay);
    void settle_units(float delay = 0.0f);
    void settle(TftdUnitNode *u, float delay);
    void show_place(TftdUnitNode *u);
    void show_settled();
    tftd::DoorKeeper _doors;
    void open_doors_ahead(TftdUnitNode *unit); // of the step it is about to take
    bool open_doors_between(TftdUnitNode *unit, const Vector3i &from, const Vector3i &to);
    bool open_door_faced(TftdUnitNode *unit);
    void close_doors();
    // Doors moving for the eye (tftd_map_door_anim.cpp); the rules change at once.
    struct DoorMotion;
    std::shared_ptr<DoorMotion> _door_motion;
    std::vector<uint32_t> _walls_before; // every tile's west << 16 | north wall, before doors move
    static void bind_door_motion_methods();
    void doors_before_move();
    void doors_moved(bool opening);
    const void *door_rig(uint16_t closed, uint16_t open, int slot);
    void start_door_motion(const Vector3i &tile, int slot, uint16_t closed, uint16_t open, bool opening);
    void end_door_motion(size_t i);
    void door_motion_tick();
    float door_leaf_stretch(const Vector3i &tile, uint16_t part) const;
    MeshInstance3D *door_model_instance(const Vector3i &tile, int slot) const;
    Ref<Mesh> _door_puff_mesh;
    void door_puff(const Vector3 &origin, const AABB &box, bool opening);
public:
    bool squad_sees_step(const TftdUnitNode *unit) const;
    bool waiting_for_door(const Vector3i &from, const Vector3i &to, int size) const;
    int get_door_motion_count() const;
    void set_door_motion_hold(float fraction); // tests, pictures: every moving door held there (0..1); -1 runs
    Dictionary get_door_rig(int part, int slot);
private:
    void _on_unit_step(const Vector3i &tile, TftdUnitNode *unit);
    bool look_before_step(TftdUnitNode *unit, const Vector3i &next);
    void _on_unit_footfall(int phase, TftdUnitNode *unit);
    int tile_footstep(const Vector3i &tile) const;
    void _on_unit_finished(const Vector3i &tile, TftdUnitNode *unit);
    // Nothing over a unit that the game would not draw over it (tftd_map_unit_front.cpp): its own tile's object is left
    // out in front of it (shaders/unit_front.gdshaderinc), and a model that reaches above its level is cut at the
    // level's top while that level is the one on show.
    PackedVector4Array _front_feet, _front_tiles;
    int _front_count = -1;
    void update_unit_front();
    std::vector<ObjectID> _ceiling_cuts;
    void cut_at_ceiling(MeshInstance3D *mi, int level);
    void show_ceiling_cuts();
public:
    void _process(double delta) override;
private:

protected:
    static void _bind_methods();
public:
    Dictionary tactical_snapshot() const;
    bool restore_tactical(const Dictionary &state);
    void issue_manifest(const Dictionary &stock);

public:
    int play_sound(int sound, const Vector3 &world_pos); // returns the entry of SAMPLE.CAT, or -1
    int get_sound_count() const;
    void set_textures_enhanced(bool v);
    bool get_textures_enhanced() const;
    void set_wear(float v);
    float get_wear() const { return _wear; }
    Ref<AudioStreamWAV> get_battle_music() const; // empty while it is being recorded: ask again
    void set_sound_enhanced(bool v);
    void set_debug_free_tu(bool on) { TftdUnitNode::debug_free_tu = on; }
    bool get_debug_free_tu() const { return TftdUnitNode::debug_free_tu; }
    void set_debug_invincible(bool on) { TftdUnitNode::debug_invincible = on; }
    bool get_debug_invincible() const { return TftdUnitNode::debug_invincible; }
    void flinch_near(const Vector3 &from, const Vector3 &to, float flight, float launch_delay, const TftdUnitNode *shooter, const TftdUnitNode *victim);
    bool get_sound_enhanced() const;
    Ref<AudioStreamWAV> get_sound_stream(int entry, bool enhanced) const;
    TftdMapNode() = default;
    ~TftdMapNode() override = default;

    void load_map_block(
        const String &tftd_root,
        const PackedStringArray &mcd_names,
        const String &map_name,
        int depth
    );

    void spawn_demo_units(const String &map_name);

    // Many map blocks with the Triton and an alien sub, see make_battlefield. Squads of up to `count` go aboard.
    void load_battlefield(const String &tftd_root, const PackedStringArray &mcd_names, const String &terrain, int seed, int blocks_x, int blocks_y, int depth);
    void spawn_battlefield_units(int count);

    void set_visible_level(int max_level);
    int get_visible_level() const { return _visible_level; }
    int get_level_count() const { return _map_data.levels; }
    int get_map_cols() const { return _map_data.cols; }
    int get_map_rows() const { return _map_data.rows; }

    void rebuild_chunk(int cx, int cy, int level);
    Vector3i pick_tile(const Vector3 &ray_origin, const Vector3 &ray_dir) const;
    Vector3i pick_wall_front(const Vector3 &ray_origin, const Vector3 &ray_dir) const;
    Vector3i drawn_door_front(const Vector3 &ray_origin, const Vector3 &ray_dir, int level, float &t_door) const;
    bool is_wall_like(uint16_t part, int slot) const;
    bool solid_for_pick(uint16_t part, int slot, int lx, int ly, int lz) const;
    Vector3 tile_to_world(const Vector3i &tile) const;
    Vector3 unit_world_pos(const Vector3i &tile) const;

    // Keys of UNIT_TYPES; used the next time units are placed.
    void set_alien_race(const String &key) { _alien_race = key; }
    String get_alien_race() const { return _alien_race; }
    void set_craft_model(const String &name) { _craft_model = name; }
    String get_craft_model() const { return _craft_model; }
    void set_squad_craft(const String &name) { _squad_craft = name; }
    String get_squad_craft() const { return _squad_craft; }
    // One of the squad's craft ("TRITON", "HAMMER", "LEVIATH") as the battle draws it from its Blender pieces, alone
    // (no battle): a Node3D named for the craft holding "Hull", its pieces joined in one mesh, its footprint centred on
    // the origin, its lowest point at y 0, in the map's units and axes (x east, z south); meta "size" (its box) and
    // "parts". Its paint keeps its checks on the model's own coordinates (own_checks). Null if the game's files or the models are missing. tftd_map_craft.cpp
    static Node3D *build_craft_model(const String &tftd_root, const String &craft);
    // The tiles a craft's map fills, in the battle's units (x across, y along), read with the battle's own load_map;
    // zero if it cannot be read. tftd_map_craft.cpp
    // Also an alien sub's (a USO type or its map's name: uso_map).
    static Vector2 craft_footprint(const String &tftd_root, const String &craft);
    // An alien sub as the battle draws it on its own map (UFO01..UFO08: docs/interception.md, "The alien subs' battle
    // maps"), alone, in the colours of a battle at `depth` (0..3: its palette and silt): as build_craft_model, but its
    // "Hull" turned so the sub's bow points along -Z (each type's own turn, meta "bow_turn"; meta "size" its box as
    // turned, "hull_size" the mesh's own); the parts the battle draws from their pictures (no Blender model) drawn so
    // here too, in model space. Null if the game's files are missing.
    // Each built once for each depth: a second build is a new node on the same mesh (meta "cached" true).
    static Node3D *build_uso_model(const String &tftd_root, const String &uso_type, int depth = 1);
    static void clear_uso_cache(); // the meshes kept (register_types: before the engine goes)
    // The map a USO type ("Survey Ship", "STR_SURVEY_SHIP", "SURVEY_SHIP" or the map's own name "UFO01") is fought
    // on; "" if none.
    static String uso_map(const String &uso_type);
    // An alien sub alone as build_uso_model builds it, but live: its map kept, its pieces joined chunk by chunk, so a
    // hit can knock out the battle's own pieces (TftdUsoTarget: hit, hits, hit_tiles). tftd_uso_target.cpp
    static Node3D *build_uso_target(const String &tftd_root, const String &uso_type, int depth = 1);
    static float uso_bow_turn(const String &map_name); // the turn about +Y (degrees) that brings its bow to -Z
    // A crash site: the sub the next battlefield sets down (a USO type or its map; "" one as the game picks), where it
    // lies (its map's first tile on the battlefield; (-1, -1, -1) if there is none), and the hits it took in the
    // interception ({tile on its own map, power}: TftdUsoTarget.hits) blown again on it, by the battle's own blasts.
    void set_alien_sub(const String &uso_type) { _alien_sub = uso_type; }
    String get_alien_sub() const { return _alien_sub; }
    Vector3i get_uso_origin() const { return _field.uso; }
    String get_uso_map_name() const { return String(_field.uso_map.c_str()); }
    int apply_uso_hits(const Array &hits);
    // The names of a tile's parts (floor, west wall, north wall, object; "" for none), as UINT1_05: for tests.
    PackedStringArray get_tile_part_names(const Vector3i &tile) const;
    // The models built in code or sculpted are of the Triton's footprint only: any other craft is generated from the rules.
    bool craft_is_generated() const { return _craft_model == "generated" || (_craft_model != "original" && _craft_model != "blender" && _squad_craft != "TRITON"); }
    void set_xcom_armour(const String &key) { _xcom_armour = key; }
    String get_xcom_armour() const { return _xcom_armour; }
    // A new unit of the given type with its weapon, not yet part of the battle.
    TftdUnitNode *create_unit(const String &key, const Vector3i &tile, int facing);

    // A mesh of the named item (see get_item_table), muzzle toward -z and grip at the origin.
    Ref<ArrayMesh> get_item_mesh(const String &name);
    int export_item_meshes(const String &dir); // tftd_map_items.cpp
    Array get_item_types() const;
    Array get_unit_items(TftdUnitNode *unit) const;
    Dictionary recovery_inventory() const;
    Array get_ground_items(const Vector3i &tile) const;
    int spawn_item(int type, const Vector3i &tile); // an item lying on a tile (tests, the craft's stores)
    TftdUnitNode *medikit_target(TftdUnitNode *actor) const;
    Dictionary use_medikit(TftdUnitNode *actor, TftdUnitNode *patient, int item, int action, int part);
    Dictionary inventory_move(TftdUnitNode *unit, int item, int container, int x, int y);
    Array apply_equipment_layouts(const Array &crew, const Array &layouts);
    Dictionary inventory_unload(TftdUnitNode *unit, int item);
    bool unit_reload(TftdUnitNode *unit);
    int get_move_cost(int from, int to) const;
    Dictionary prime_item(TftdUnitNode *unit, int item, int turns);
    Dictionary throw_item(TftdUnitNode *unit, int item, const Vector3i &target);
    int get_throw_range(TftdUnitNode *unit, int item, const Vector3i &target) const;
    Ref<ShaderMaterial> get_item_material(const String &name);
    const tftd::ItemModel *item_model(const std::string &name);
    bool is_standable(const Vector3i &tile) const;
    bool select_unit_at(const Vector3i &tile);
    TftdUnitNode *get_selected_unit() const { return _selected_unit; }
    Array get_reachable_tiles() const;
    Dictionary preview_path(const Vector3i &dest) const;
    void debug_place_unit(TftdUnitNode *unit, const Vector3i &tile); // tests: puts a unit anywhere
    bool order_move(const Vector3i &dest);
    // The player's walk: as far toward `dest` as the rules allow. Out of reach, the unit stops where its time units
    // (less `keep_tu`) run out; with no way there at all it heads for the reachable tile nearest to it.
    // 0 = no step possible, 1 = all the way, 2 = part of the way, 3 = toward the nearest place it can reach.
    int order_move_toward(const Vector3i &dest, int keep_tu);
    void end_turn();
    Dictionary use_sensor(TftdUnitNode *actor, int item);
    Dictionary use_mc_reader(TftdUnitNode *actor, TftdUnitNode *target, int item);
    int molecular_attack(TftdUnitNode *actor, TftdUnitNode *target, bool panic);
    int objective_count(int special) const;
    int get_turn_number() const { return _turn_number; }
    int get_active_faction() const { return _active_faction; }
    // tftd_map_combat.cpp
    int update_visibility(); // returns how many aliens came into view
    void reveal_map();
    Dictionary get_part_info(int part) const;       // all of it shown as seen before (tests, pictures)
    void set_battle_time(int hour, int minute); // the local time when the craft lands, for the sun's light
    int get_battle_hour() const { return _battle_minutes / 60; }
    int get_battle_minute() const { return _battle_minutes % 60; }
    int get_sun_shade() const;      // 0 full light .. 16 dark
    int get_tile_shade(const Vector3i &tile) const;
    void update_light();
    TypedArray<Vector3i> get_flare_tiles() const; // chemical flares lying on the ground (they give light)
    int get_tile_fog(const Vector3i &tile) const;
    PackedByteArray compare_sight(const Vector3i &tile, int facing) const; // the original's look round against the rays (probe)
    int get_tile_seen(const Vector3i &tile) const; // the original's seen bits: 1 west wall, 2 north wall, 4 floor and object
    void look_up_or_down(TftdUnitNode *unit, int up); // as the game, when the view goes a level up (+1) or down (-1)
    void show_seen(const PackedByteArray &bits); // draws the map as if these seen bits were all X-COM knows (probe pictures)
    Vector3i get_tile_parts_xyz(const Vector3i &tile) const; // (floor, object, west * 65536 + north), for tests
    TftdUnitNode *unit_at(const Vector3i &tile) const;
    void make_room_on_waking(TftdUnitNode *unit); // one coming round under another steps to a free tile beside him
    bool can_see(TftdUnitNode *viewer, TftdUnitNode *target) const;
    bool has_clear_shot(TftdUnitNode *shooter, const Vector3i &tile) const;
    bool weapon_blocked_on_land(TftdUnitNode *unit) const;
    bool can_shoot(TftdUnitNode *shooter, bool aimed) const;
    int get_max_waypoints(TftdUnitNode *shooter) const; // 0: its shots are not steered
    int get_shot_tu(TftdUnitNode *shooter, bool aimed) const;
    int get_hit_chance(TftdUnitNode *shooter, bool aimed) const;
    Dictionary auto_shot_info(TftdUnitNode *shooter) const;
    Dictionary unit_auto_shot(TftdUnitNode *unit, const Vector3i &target_tile, bool force_fire);
    Dictionary fire_auto_shot(const Vector3i &target_tile, bool force_fire = false);
    Dictionary fire_shot(const Vector3i &target_tile, bool aimed, bool force_fire = false);
    Dictionary launch(const Array &waypoints); // tiles; the selected unit
    Dictionary unit_launch(TftdUnitNode *shooter, const Array &waypoints);
    Dictionary unit_fire(TftdUnitNode *shooter, const Vector3i &target_tile, bool aimed, bool force_fire = false);
    bool apply_terrain_damage(const Vector3i &tile, int part, int damage);
    int terrain_hit_damage(int power, int damage_type, const Vector3i &tile, int part) const; // a rolled direct hit; -1: none
    Dictionary explode_at(const Vector3i &center, int power, int damage_type); // a blast as a grenade's of that power
    void set_tile_part(const Vector3i &tile, int part, int mcd);
    bool order_turn(const Vector3i &toward);
    // The selected unit kneels down (4 TUs) or stands up (8 TUs), as in the game.
    bool order_kneel();
    bool order_spend_all(); // gives away the rest of its TUs
    bool is_craft_tile(const Vector3i &tile) const;
    bool unit_turn(TftdUnitNode *unit, const Vector3i &toward);
    bool has_shot_from(TftdUnitNode *shooter, const Vector3i &from, const Vector3i &target) const;
    Array get_units() const;
    Array reachable_tiles_for(TftdUnitNode *unit, int max_tu) const;
    int path_cost_for(TftdUnitNode *unit, const Vector3i &dest) const;
    bool unit_move(TftdUnitNode *unit, const Vector3i &dest);
    bool start_walk(TftdUnitNode *unit, const tftd::PathResult &res, int rise);

    bool any_unit_moving() const;
    bool any_unit_dying() const;
    Vector3i pick_unit(const Vector3 &ray_origin, const Vector3 &ray_dir) const;
    int get_unit_count() const { return static_cast<int>(_units.size()); }
};

} // namespace godot
