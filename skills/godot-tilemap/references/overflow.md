- `godot-2d-movement` for characters that walk on these tiles.
- `godot-physics` for the collision layers/masks tile collisions take part in.
- `procedural-gen` for generating the cell layout.
- `create-game-assets` for drawing the tile sheet.
- `level-design` / `roguelike` for design practice and grid-based genres.

## Version notes

Last verified: 2026-12-16 against Godot 4.8-stable: the notes below match the 4.8 class
reference, and its GDScript snippets were compile-checked on a 4.8 headless binary,
with errors only for names your project supplies (API cheat sheets were checked name by name against the 4.8 class reference).

- `TileMap` has been deprecated in favor of `TileMapLayer` since 4.3.
- `TileMapLayer.tile_map_data` is stored as a `PackedByteArray` in scenes.

Sources: [TileMapLayer @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/modules/tilemap/doc_classes/TileMapLayer.xml),
[TileSet @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/modules/tilemap/doc_classes/TileSet.xml),
[TileSetAtlasSource @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/modules/tilemap/doc_classes/TileSetAtlasSource.xml),
[tile_map_layer.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/modules/tilemap/tile_map_layer.cpp),
[Using TileMaps](https://docs.godotengine.org/en/stable/tutorials/2d/using_tilemaps.html).
