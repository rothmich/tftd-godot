extends Node
## Clears the game's Engine metadata ("tftd_...") as the tree closes. Engine's metadata outlives the scene tree, so a
## GDScript object kept there (the Geoscape's state and its news, an interception's setting) was freed after GDScript
## itself had shut down, and the game crashed on quitting. This node lives on the root and goes with the tree, before
## GDScript does; scene changes never touch it.

const NAME := "ExitGuard"

## Puts the guard on the root once (the screens that keep their state in Engine's metadata call it).
static func ensure(tree: SceneTree) -> void:
	if tree == null or tree.root.get_node_or_null(NAME) != null:
		return
	var n = new()
	n.name = NAME
	tree.root.add_child.call_deferred(n) # the root may be busy adding the scene that asks

func _exit_tree() -> void:
	for m in Engine.get_meta_list():
		if str(m).begins_with("tftd_"):
			Engine.remove_meta(m)
