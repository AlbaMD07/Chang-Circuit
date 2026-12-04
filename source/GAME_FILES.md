# The user's F1 25 files (EA data: never in git)

| | |
|---|---|
| File | `Dubai_game_files.zip` from Dubai's `tools/collect/COLLECT_FOR_DUBAI.bat`, re-collected 28 Nov 2026 (the user's Drive, 4 Dec) |
| Size, sha256 | 881,848,171 bytes; `9a4cf336e3a2e17d936ee45eda1e0a30873c1ca297ac6ec8e136c1307862ef5c` (Dubai's 10 Nov copy was `f71efffb…`) |
| Check | 136 files; every md5 in its `md5.txt` passes |
| `gamedatabases.2025.bin` | sha256 `2db2c2350403a4f0ff0aa096cd88beb1f77c5330e868fcef109facdcbee5e0cf` |
| Contents | Bahrain's common, 9 world files, bakes, probes, every team's AI; EA's AI library (28 stock tracks, team laps) |

Laid out as `third_party_private/game/2025_asset_groups/...` (batches merged), `third_party_private/db/`,
`third_party_private/ai` (Aragón's layout, so its build chain reads them unchanged).

## The known-good community package: Autopolis (received 4 Dec 2026)

Both sibling chains copy a few shared EA resources and the package layout from a working community package; neither is
in the Bahrain collection. Aragón's chain (the one Chang follows) names Sviter's Autopolis 1.1.5. The user sent the
KMT-fixed **Autopolis 1.2.1** (`autopolis.erp`, sha256 `42c6b59fefae0a3d5e661025ea9c1deeaa427521aae1565c938036766c7b7c5e`):
route4's six shared resources (the four `sequence_data` .tod files, `sequence_test.todconfig`,
`vfx_package/particles/default.ppkb`) are in it, so it serves (lesson 8). Kept in `third_party_private/` (git-ignored).
Dubai's chain starts from the user's KMT H86 package instead.
