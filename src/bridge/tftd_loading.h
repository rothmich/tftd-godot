#pragma once
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/classes/image.hpp>
#include <atomic>
#include <mutex>
#include <thread>
#include <vector>

class TftdLoading : public godot::RefCounted {
    GDCLASS(TftdLoading, godot::RefCounted)
    std::vector<godot::PackedByteArray> frames;
    std::atomic<bool> stopped{false};
    std::atomic<int> presented{0};
    std::thread worker;
    std::mutex lock;
    int step = 0;
    std::wstring caption, title, category;
    godot::PackedByteArray preview;
    void play(int64_t window);
protected:
    static void _bind_methods();
public:
    bool start(int64_t window, godot::Array sequence, godot::String name, godot::String group);
    void stage(int index, godot::String text);
    void stop();
    int frame_count() const { return presented.load(); }
    godot::Ref<godot::Image> snapshot();
    ~TftdLoading() override { stop(); }
};
