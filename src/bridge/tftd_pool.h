#pragma once
#include "game/pool_wave.h"
#include <godot_cpp/classes/node.hpp>
#include <godot_cpp/classes/image_texture.hpp>
#include <godot_cpp/classes/shader_material.hpp>
#include <godot_cpp/classes/plane_mesh.hpp>

namespace godot {
class TftdPool final : public Node {
    GDCLASS(TftdPool, Node)
    tftd::PoolWave wave;
    Ref<ImageTexture> texture;
    PackedByteArray data;
    float accumulator = 0, elapsed = 0;
    int cycle = 0;
    struct Pulse { float x, y, amplitude, delay; };
    std::vector<Pulse> pulses;
    void upload();
protected:
    static void _bind_methods();
public:
    Ref<PlaneMesh> patch;
    static TftdPool *find(Node *level);
    static TftdPool *attach(Node *level, int cols, int rows);
    void mark(int x, int y, bool wet) { wave.tile(x,y,wet); }
    void splash(float x, float y, float strength, float delay);
    void _process(double delta) override;
};
}
