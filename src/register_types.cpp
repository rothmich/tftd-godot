#include "bridge/tftd_loading.h"
#include "bridge/tftd_pool.h"
#include "register_types.h"
#include "bridge/tftd_geo_world.h"
#include "bridge/tftd_map_node.h"
#include "bridge/tftd_music_bank.h"
#include "bridge/tftd_sound_bank.h"
#include "bridge/tftd_unit_node.h"
#include "bridge/tftd_uso_target.h"
#include "mesh/item_model_builder.h"
#include "mesh/unit_model_builder.h"

#include <gdextension_interface.h>
#include <godot_cpp/core/defs.hpp>
#include <godot_cpp/godot.hpp>

using namespace godot;

void initialize_tftd_module(ModuleInitializationLevel p_level) {
    if (p_level != MODULE_INITIALIZATION_LEVEL_SCENE) {
        return;
    }
    ClassDB::register_class<TftdLoading>();
    ClassDB::register_class<TftdPool>();
    ClassDB::register_class<TftdMapNode>();
    ClassDB::register_class<TftdUnitNode>();
    ClassDB::register_class<TftdGeoWorld>();
    ClassDB::register_class<TftdUsoTarget>();
}

void uninitialize_tftd_module(ModuleInitializationLevel p_level) {
    if (p_level != MODULE_INITIALIZATION_LEVEL_SCENE) {
        return;
    }
    tftd::clear_unit_model_cache();
    tftd::clear_item_model_cache();
    tftd::clear_sound_cache();
    tftd::clear_music_cache();
    TftdMapNode::clear_uso_cache();
}

extern "C" {
GDExtensionBool GDE_EXPORT tftd_library_init(
    GDExtensionInterfaceGetProcAddress p_get_proc_address,
    const GDExtensionClassLibraryPtr p_library,
    GDExtensionInitialization *r_initialization
) {
    godot::GDExtensionBinding::InitObject init_obj(p_get_proc_address, p_library, r_initialization);

    init_obj.register_initializer(initialize_tftd_module);
    init_obj.register_terminator(uninitialize_tftd_module);
    init_obj.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);

    return init_obj.init();
}
}
