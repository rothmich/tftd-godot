#pragma once

#include "loaders/tftd_geo.h"

#include <godot_cpp/classes/audio_stream_wav.hpp>
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/string.hpp>

using namespace godot;

// The Geoscape's world: the seas of the game's world map (WORLD.DAT) with their textures (TEXTURE.DAT) and the
// Geoscape palette, read from the player's game folder each time and never stored. It paints them into a map of the
// whole globe (longitude across, latitude down) for the globe's material, and says which sea, if any, lies at a point.
class TftdGeoWorld : public RefCounted {
    GDCLASS(TftdGeoWorld, RefCounted)

public:
    bool load(const String &tftd_root);
    int get_polygon_count() const { return static_cast<int>(_polygons.size()); }
    int get_texture_count() const { return static_cast<int>(_textures.size()); }
    // width x width/2 pixels; `detail` picks one of the game's three texture sets (0 the finest).
    Ref<Image> render_map(int width, int detail = 0) const;
    // The texture number of the sea at a point (degrees), -1 on land.
    int get_texture_at(float lat, float lon) const;
    // The corners of polygon i as Vector2(lon, lat) degrees, for drawing outlines.
    PackedVector2Array get_polygon(int i) const;
    // A tune of the game's GM.CAT played by the project's orchestra (tftd_music_bank): empty while it is being
    // recorded, so ask again. 2 the main menu, 3 to 8 the Geoscape, 9 to 11 an interception.
    Ref<AudioStreamWAV> get_music(int tune) const;
    // Entry `entry` of the player's SOUND/SAMPLE.CAT (the sound bank the battle uses; `enhanced` the cleaned-up copy),
    // with no world loaded: for the strategy screens' button click (120) and window sound (98), scripts/ui_click.gd.
    static Ref<AudioStreamWAV> get_sound(const String &tftd_root, int entry, bool enhanced = true);

protected:
    static void _bind_methods();

private:
    std::vector<tftd::GeoPolygon> _polygons;
    std::vector<std::array<uint8_t, 1024>> _textures;
    tftd::Palette _palette{};
    std::string _root;
};
