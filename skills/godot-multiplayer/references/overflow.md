func _enter_tree() -> void:
    set_multiplayer_authority(name.to_int())  # Pattern 3; also sets both synchronizers
    $ServerSync.set_multiplayer_authority(1)  # after that line, or it is overwritten
    # Before the synchronizers enter the tree, so spawned copies get the config.
    # Paths are relative to root_path (default "..", the synchronizer's parent).
    var owned := SceneReplicationConfig.new()
    owned.add_property(^".:position")
    owned.property_set_replication_mode(^".:position",
        SceneReplicationConfig.REPLICATION_MODE_ALWAYS)    # unreliable, every interval
    $OwnerSync.replication_config = owned
    var server_owned := SceneReplicationConfig.new()
    for property: NodePath in [^".:health", ^".:score"]:
        server_owned.add_property(property)
        server_owned.property_set_replication_mode(property,
            SceneReplicationConfig.REPLICATION_MODE_ON_CHANGE)  # reliable, only when changed
    $ServerSync.replication_config = server_owned
```

Change `health` and `score` only on the server, e.g. after a server-side check like
Pattern 2's `_can_fire()`. Per-peer visibility (`public_visibility`, `set_visibility_for`)
is in the reference.

### 5. Host or join from the command line (for the smoke test)

```gdscript
func _ready() -> void:
    var args := OS.get_cmdline_user_args()   # only the arguments after `--`
    if "--host" in args:
        host()
    elif "--join" in args:
        var i := args.find("--join")
        join(args[i + 1] if i + 1 < args.size() else "127.0.0.1")
```

## Gotchas

- **RPC checksum.** Every `@rpc` method in a script must exist on client and server builds,
  *even unused ones*: Godot checksums the RPC method names and prints `The rpc node checksum
  failed` on a mismatch. Annotations, argument names and counts are not checked, so a
  differing `@rpc(...)` line goes unreported and each side applies its own settings. Share
  one script so annotations stay identical.
- **Default `@rpc` is `"authority"`.** Calls from other peers are dropped unless the mode
  is `"any_peer"`. Add `"call_local"` when the host is also a player.
- **`RPC 'x' is not allowed on node ... from: 1. Mode is "authority"`** → the server called
  an `"authority"` RPC on a node a client owns. "Authority" means the node's authority, not
  the server. Use `"any_peer"` plus a `get_remote_sender_id() == 1` check, or move
  server-driven RPCs to a server-owned node (e.g. a game manager).
- **NodePaths must match across peers.** RPC routing uses the node path; spawn with
  identical names everywhere (`MultiplayerSpawner`, or `add_child(node, true)` after
  setting `name`).
- **Clients print `... unable to process the pending spawn since it has no network ID` or
  `Condition "!node || !sync->get_replication_config_ptr()" is true`** → a spawned node set
  its authority or its synchronizer's `replication_config` in `_ready()`. Set both in
  `_enter_tree()` (Patterns 3 and 4).
- **Trusting the client.** Never let clients set authoritative state (health, score, hits)
  directly. Send intent, validate on the server, then broadcast or sync it from a
  server-owned synchronizer (Pattern 4). Pattern 3 does trust the owner's position, which
  suits co-op; for competitive play keep the avatar on the server and give the client only an
  input synchronizer, as in Godot's Scene Replication article.
- **Server damage never shows on the client, or the client's value wins, and nothing is
  printed** → the property is on a synchronizer the client owns: `set_multiplayer_authority(id)`
  on the avatar also sets its child synchronizers. Hand the state synchronizer back to the
  server after that call (Pattern 4).
- **RPCs live on Nodes and carry plain data.** `@rpc` works only on `Node`-derived
  classes, not `Resource`/`RefCounted`, and Objects and Callables do not serialize. Send
  ints, strings, arrays, dictionaries and packed arrays.
- **Disconnect by resetting the peer**: `multiplayer.multiplayer_peer =
  OfflineMultiplayerPeer.new()`.
- **Port already in use** in the smoke test → a previous server is still running; the
  `timeout` wrapper ends it, or pick another port.
- **Android exports need the INTERNET permission** in the export preset, or all
  networking is blocked.

## References

- Read `references/replication-and-rpc.md` when you need the full `@rpc` argument rules,
  `MultiplayerSpawner` with a custom `spawn_function`, which peer should own each
  synchronizer, synchronizer visibility filters, `SceneMultiplayer` authentication,
  transfer-mode choices, or a lobby skeleton.

## Related skills

- `godot-nodes-scenes` for instancing the scenes that get spawned and synced.
- `godot-signals-groups` for connection signals and event flow.
- `godot-export` for a headless dedicated-server build.
- `godot-gdscript-headless-testing` to keep server-logic tests in CI.

## Version notes

Last verified: 2026-12-20 against Godot 4.8-stable: the notes below match the 4.8 class
reference and `multiplayer_spawner.cpp`, and its GDScript snippets were compile-checked on a 4.8 headless binary,
with errors only for names your project supplies (API cheat sheets were checked name by name
against the 4.8 class reference). Patterns 1, 3, 4 and 5 pass the repo's two-instance
headless test: the server's `health` and `score` reach the client, the client's own writes
do not reach the server, and its movement does.

- `SceneReplicationConfig.property_set_sync`/`property_set_watch` are deprecated; use
  `property_set_replication_mode()`.
- `MultiplayerSynchronizer.public_visibility` defaults to `true`; `MultiplayerSpawner.spawn()`
  errors without a `spawn_function`.

Sources: [SceneReplicationConfig @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/modules/multiplayer/doc_classes/SceneReplicationConfig.xml),
[ENetMultiplayerPeer @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/modules/enet/doc_classes/ENetMultiplayerPeer.xml),
[OS.get_cmdline_user_args @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/doc/classes/OS.xml),
[MultiplayerSynchronizer @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/modules/multiplayer/doc_classes/MultiplayerSynchronizer.xml),
[High-level multiplayer](https://docs.godotengine.org/en/stable/tutorials/networking/high_level_multiplayer.html),
[Scene Replication](https://godotengine.org/article/multiplayer-in-godot-4-0-scene-replication/).
