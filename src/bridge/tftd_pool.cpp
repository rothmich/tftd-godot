#include "bridge/tftd_pool.h"
#include <godot_cpp/classes/image.hpp>
#include <godot_cpp/classes/resource_loader.hpp>
#include <godot_cpp/classes/shader.hpp>
using namespace godot;

void TftdPool::_bind_methods() {
    ClassDB::bind_method(D_METHOD("splash", "x", "y", "strength", "delay"), &TftdPool::splash);
}
TftdPool *TftdPool::find(Node *level) {
    return level ? Object::cast_to<TftdPool>(level->get_node_or_null(NodePath("PoolPhysics"))) : nullptr;
}
TftdPool *TftdPool::attach(Node *level, int cols, int rows) {
    auto *pool=memnew(TftdPool);
    pool->set_name("PoolPhysics");
    pool->wave.reset(cols,rows);
    pool->data.resize(pool->wave.width*pool->wave.height*4);
    pool->data.fill(128);
    pool->upload();
    Ref<ShaderMaterial> mat;
    mat.instantiate();
    const Ref<Shader> shader=ResourceLoader::get_singleton()->load("res://shaders/base_pool.gdshader");
    mat->set_shader(shader);
    mat->set_shader_parameter("state_map",pool->texture);
    mat->set_shader_parameter("grid",Vector2(pool->wave.width,pool->wave.height));
    mat->set_shader_parameter("cells_per_metre",float(tftd::PoolWave::N)/2.f);
    pool->patch.instantiate();
    pool->patch->set_size(Vector2(2,2));
    pool->patch->set_subdivide_width(15);
    pool->patch->set_subdivide_depth(15);
    pool->patch->set_material(mat);
    level->add_child(pool);
    pool->set_process(true);
    return pool;
}
void TftdPool::splash(float x, float y, float strength, float delay) {
    pulses.push_back({x,y,std::clamp(strength,-3.f,3.f),delay});
}
void TftdPool::upload() {
    auto *raw=data.ptrw();
    auto byte=[](float f){return uint8_t(std::clamp(f+128.f,0.f,255.f));};
    for (int k:wave.cells) {
        raw[k*4]=byte(630.f*wave.h[k]);
        raw[k*4+1]=byte(930.f*(wave.diff(k,1)-wave.diff(k,-1)));
        raw[k*4+2]=byte(930.f*(wave.diff(k,wave.width)-wave.diff(k,-wave.width)));
        raw[k*4+3]=uint8_t(std::min(255.f,155.f*std::abs(wave.velocity[k])));
    }
    auto image=Image::create_from_data(wave.width,wave.height,false,Image::FORMAT_RGBA8,data);
    if (texture.is_null()) texture=ImageTexture::create_from_image(image);
    else texture->update(image);
}
void TftdPool::_process(double delta) {
    constexpr float dt=tftd::PoolWave::dt;
    accumulator+=std::min(.1f,float(delta));
    if (accumulator<dt) return;
    if (wave.dirty) {
        wave.index();
        data.fill(128);
    }
    if (wave.cells.empty()) { accumulator=0; pulses.clear(); return; }
    while (accumulator>=dt) {
        accumulator-=dt;
        elapsed+=dt;
        // Gentle circulation from the pumps, independent of the combat RNG.
        if (elapsed>=.16f || !cycle) {
            elapsed=0;
            const int k=wave.cells[(unsigned(++cycle)*7919u)%wave.cells.size()];
            wave.disturb((k%wave.width-.5f)/wave.N,(k/wave.width-.5f)/wave.N,.71f);
        }
        for (auto it=pulses.begin();it!=pulses.end();) {
            it->delay-=dt;
            if (it->delay>0) { ++it; continue; }
            wave.disturb(it->x,it->y,it->amplitude);
            it=pulses.erase(it);
        }
        wave.step();
    }
    upload();
}
