"""Run a KMT kuwaitpkg module for Chang, with the edits Chang's inputs need (Aragón's tools/aragon/kmt_run.py, adapted;
the notes below are Aragón's where not marked Chang).

    . tools/chang/env.sh && cd vendor/kuwait-f1-mod/tools/package && $PY <repo>/tools/chang/kmt_run.py <module> [args...]

The Kuwait toolchain is a pinned submodule, so it is not edited.  Instead an import hook rewrites the source of
the kuwaitpkg modules as they load (also the module run as __main__).  Every edit names the text it replaces,
which must occur in that module (`count` times, or at least once for `"*"`); if the Kuwait repo changes, the
run stops instead of silently doing something else.

Edits:
  * every module: the archive name "kuwaitc.erp" is the build code's (buriram.erp).  15 modules hard-code it.
  * route9 merges corner complexes by KMT's own corner numbers and asserts KMT's 20 corners.  Aragón's
    (1-based, trackgen corners.csv): T7+T8 (87 m apart, the corkscrew), T11+T12 (100 m), T13+T14 (the hairpin
    and the left after it, 99 m) merge; T16 (a 9-degree kink on the main straight) drops.  16 -> 12 corner
    lines (Bahrain 11, Autopolis 14).
  * tsreach caps each volume at the half-way line to parts of the lap more than FAR_M (80 m) along it.  At
    Aragón's T13 hairpin (legs 32.7-40 m apart, 167 deg, R 11 m) the sections round the apex are within 80 m of
    both legs, so their volumes fanned over the other leg's ground (tools/chang/ts_territory.py: 51 points).
    FAR_M = $ARAGON_TS_FAR_M (default 40: the least unreachable ground of 40 / 30 / 25).  Each leg also stops
    SEP_M (1.5 m) short of the half-way line, which left a 3 m strip between the hairpin's legs that no volume
    holds (a car there is reset: 332 m2 at s 4,500 L): SEP_M = $ARAGON_TS_SEP_M (default 0.25).  With Fenryr's
    walls as the barriers (closer to the track), 1.5 m past the wall left ground uncovered (trackspace.reach
    471 m2 FAIL); WALL_MARGIN_M = $ARAGON_TS_WALL_MARGIN_M (default 5: 226 m2 WARN; the extra only reaches ground
    behind a wall).
  * camtrack.cameras anchors the TV cameras on Bahrain's 9 corner-start lines, matched in lap order to 9 corner
    complexes (KMT's own labels).  Aragón's, spread round the lap as Bahrain's are: T1, T2-T3, T4-T5, T6,
    T7-T8 (the corkscrew), T9-T10, T11-T12, T13-T14 (the hairpin), T15.
  * groundseat.drawn_ground takes the first resource named *_terrain.idf?context=render; in Aragón's archive
    that is the outer terrain (the ring beyond the track), so nothing found the road (stocklayers: "no ground
    under the x-mode marking").  It skips "outer", as lint's own mesh loader does.
  * trackside: marshal posts only behind a wall (require_wall, as KMT's stands2 rebuilt them): the T13
    hairpin's inside has no barrier, and 3 posts stood on drivable run-off there (lint scene.drivable).
  * sceneaudit: Bahrain runs clockwise with its pit lane on the driver's right, Aragón anticlockwise with it on
    the left, so racescenes mirrors the pit set (flip): each pit board stands at its own garage but its nearest
    neighbour board is 8 m behind instead of ahead, and RaceSuccess / RaceFail swap sides.  Accepted, as KMT
    accepts its own layout differences.
  * flags: route3.flag() draws Kuwait's flag into the menu pictures and stocklayers paints it on the race-intro
    waver; both draw Spain's instead (tools/chang/aragon_flags.py), and the intro flag's own resources are
    named for Aragón (context=buriram, *_esp_*), not Kuwait.
  * route7, route10, route11 lay the track-acclimatisation programme (taprogram) on trackgen's 16 corners; they
    read the official corner table instead (18 turns: the user chose the car-layout numbering) (tracks/buriram/corners_official.csv), so it matches the
    manifest's numberOfCorners 18.  gamedata/corners.csv stays trackgen's (route9 and camtrack number by it).
  * colourfix paints the kerbs (red / yellow 1 m blocks) and the edge band from track.json as KMT's; it also
    turns the pit lane into Kuwait's light concrete, which Aragón's isn't: that step is skipped.  Its names
    follow Aragón's package (tracks/buriram/: assemble renamed Bahrain's terrain textures there).
  * f1garages hard-codes KMT's pit building side ("game-frame left of travel for this track"); Aragón's building
    is on the other side of its pit lane: placed as written, the pit boxes stood 3.9 m from the track's
    centreline (on the circuit) instead of 24 m out where Fenryr's and trackgen's are.  The side is flipped.
  * route4: KMT's Autopolis was an earlier release (485,948,086 bytes); the user's is 1.1.5 (493,170,499),
    split into the same 25 MiB parts by tools/chang/link_game_files.sh.  route4 writes each part into a
    bytearray slice, which grows past its size constant, so the whole archive is read either way; the constant
    is set to the real size anyway.
"""
from __future__ import annotations

import importlib.abc
import importlib.machinery
import json
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = json.loads(Path(os.environ.get("TRACK_JSON") or ROOT / "tracks/buriram/build.json").read_text())["code"]

ARAGON_MERGE = []   # Chang: no two of trackgen's 11 corners are close enough to share lines (apexes >= 121 m apart)
ARAGON_DROP = []


def _autopolis_size() -> int:
    parts = sorted((ROOT / "third_party_private/autopolis_parts").glob("autopolis.erp.part[0-9][0-9][0-9]"))
    return sum(p.stat().st_size for p in parts)


# module -> [(old, new, count)]; count "*" = at least once
EDITS: dict[str, list[tuple[str, str, object]]] = {
    "*": [("kuwaitc.erp", f"{CODE}.erp", "*"),
          # intermediate zips stored, not deflated: nothing reads them but validate_test's namelist check, and
          # 13 deflates of ~360 MB cost ~2.5 min a build (docs/LESSONS_ARAGON.md §23); deliver.py makes the real ones
          ("zipfile.ZIP_DEFLATED, compresslevel=6", "zipfile.ZIP_STORED", "*"),
          ("zipfile.ZIP_DEFLATED, compresslevel=9", "zipfile.ZIP_STORED", "*")],
    "kuwaitpkg.route9": [
        ("MERGE = [(3, 4), (5, 6), (8, 9), (10, 11), (13, 14), (15, 16)]", f"MERGE = {ARAGON_MERGE}", 1),
        ("DROP = [19]", f"DROP = {ARAGON_DROP}", 1),
        ("    assert len(track_cs) == 20 and len(track_bl) == 20, (len(track_cs), len(track_bl))\n",
         "    assert len(track_cs) == len(track_bl) == 11, (len(track_cs), len(track_bl))  # Chang\n", 1),
    ],
    "kuwaitpkg.tsreach": [
        ("FAR_M = 80.0 ", f"FAR_M = {float(os.environ.get('ARAGON_TS_FAR_M', '40'))} ", 1),
        ("SEP_M = 1.5 ", f"SEP_M = {float(os.environ.get('ARAGON_TS_SEP_M', '0.25'))} ", 1),
        ("WALL_MARGIN_M = 1.5 ", f"WALL_MARGIN_M = {float(os.environ.get('ARAGON_TS_WALL_MARGIN_M', '5'))} ", 1),
    ],
    "camtrack.cameras": [
        ('KUWAIT_COMPLEXES = [["T1"], ["T2"], ["T3", "T4", "T5"], ["T6"], ["T7"], ["T10", "T11"], ["T12", "T13"],\n'
         '                    ["T17", "T18"], ["T20"]]',
         'KUWAIT_COMPLEXES = [["T1"], ["T2"], ["T3"], ["T4", "T5"], ["T6"], ["T7"], ["T8", "T9"],\n'
         '                    ["T10"], ["T11"]]   # Chang (trackgen labels)', 1),
    ],
    "kuwaitpkg.groundseat": [
        ('if r.name.endswith("_terrain.idf?context=render")).split(".idf")[0]',
         'if r.name.endswith("_terrain.idf?context=render") and "outer" not in r.name).split(".idf")[0]', 1),
    ],
    "kuwaitpkg.trackside": [
        ('posts = marshal_posts(W, P, crowd, float(cfg.get("marshal_spacing_m", 215.0)), rep)',
         'posts = marshal_posts(W, P, crowd, float(cfg.get("marshal_spacing_m", 215.0)), rep, require_wall=True)', 1),
        # every piece of a post behind a barrier, as lint's scene.drivable judges it (tools/chang/post_walled.py)
        ("        self.wall_xz = P[wall].mean(1)[:, [0, 2]]\n",
         "        self.wall_xz = P[wall].mean(1)[:, [0, 2]]\n        self._pw_tris = P[wall][:, :, [0, 2]]\n", 1),
        ("                if not W.free(foot[1:], tol=0.45):\n                    continue\n",
         "                if not W.free(foot[1:], tol=0.45):\n                    continue\n"
         "                if not __import__('post_walled').members_walled(W, mats):\n                    continue\n", 1),
    ],
    "kuwaitpkg.sceneaudit": [
        ("ACCEPTED_PREFIX = {\n",
         "ACCEPTED_PREFIX = {\n"
         "    ('animatedcharacters_pitboard/TimingBoardPlacementLeft', 'animatedcharacters_pitboard/TimingBoardPlacementLeft'):\n"
         "        'Chang (as Aragon): pit lane on the driver\\'s left (Bahrain: right), pit set mirrored; each board at its own garage',\n"
         "    ('cutsceneplacement/CutscenePlacementRace', 'cutsceneplacement/CutscenePlacementRace'):\n"
         "        'Chang (as Aragon): pit set mirrored (pit lane on the driver\\'s left), success and fail swap sides',\n", 1),
    ],
    "kuwaitpkg.route3": [
        ('    """Kuwait flag: green / white / red bands, black trapezoid at the hoist."""\n',
         '    """Thailand\'s flag (Chang: tools/chang/chang_flags.py)."""\n'
         '    return __import__("chang_flags").thai_image(w, h)\n', 1),
    ],
    "kuwaitpkg.stocklayers": [
        ("SF.paint_kuwait(flag)", '__import__("chang_flags").paint_thai(flag)', 1),
        ("intro_flag_b_anim.emb?context=kuwaitc", "intro_flag_b_anim.emb?context=buriram", 1),
        ("intro_flag_b_kwt.material", "intro_flag_b_tha.material", 1),
        ("intro_flag_kwt_02_d.tif", "intro_flag_tha_02_d.tif", 1),
    ],
    "kuwaitpkg.route7": [
        ('R6.GAMEDATA / "corners.csv"', f'__import__("pathlib").Path({str(ROOT / "tracks/buriram/corners_official.csv")!r})', 1),
        ("set(nc) == {20}", "set(nc) == {12}", 1),
        ("taprogram: 20 corners per programme = manifest numberOfCorners 20",
         "taprogram: 12 corners per programme = manifest numberOfCorners 12", 1),
    ],
    "kuwaitpkg.route10": [
        ('R6.GAMEDATA / "corners.csv"', f'__import__("pathlib").Path({str(ROOT / "tracks/buriram/corners_official.csv")!r})', 1),
    ],
    "kuwaitpkg.route11": [
        ('R6.GAMEDATA / "corners.csv"', f'__import__("pathlib").Path({str(ROOT / "tracks/buriram/corners_official.csv")!r})', 1),
    ],
    "kuwaitpkg.colourfix": [
        ("tracks/bahrain/terrain/textures/bah_rumble_unique_a_01_dh", "tracks/buriram/terrain/textures/bah_rumble_unique_a_01_dh", 1),
        ("environment_package/tracks/kuwaitc/", "environment_package/tracks/buriram/", "*"),
        ("    res = pit_lane(res, rep)\n", "    rep['pit_lane'] = 'Chang: asphalt, unchanged'\n", 1),
        # KMT's edge band is Nukedrop's AC texture, which Aragón doesn't have: skipped (Fenryr's bands come with
        # the scenery stage); the report's blocks line follows track.json
        ("    he, esrc = decode(res[idx[EDGE + \".image\"]])\n    edge = vivid_mint(esrc)\n"
         "    surf, srv = texture_resources(EDGE, SurfaceHeader(70, he.width, he.height, he.mips), bc7_chain(edge, he.mips))\n"
         "    res[idx[EDGE + \".image\"]] = surf\n    res[idx[EDGE]] = srv\n",
         "    esrc = edge = np.zeros((1, 1, 4), np.uint8)   # Aragon: no AC edge-band texture\n", 1),
        ('"blocks_per_4m": ["red", "white", "green", "white"]', '"blocks_per_4m": list(CFG["colours"]["kerb_blocks"])', 1),
    ],
    "kuwaitpkg.f1garages": [
        ("        b = -left\n", "        b = left   # Aragon: the pit building is on the other side of the lane\n", 1),
        # 0.26: every mode world gets Bahrain's own garage set for that mode (Dubai lesson 68; the Aragon audit
        # section 8: two shared sets, so the 2026 My Team garage was closed and unbranded).  Perches go on the pit
        # wall as before (garage_layer + PIT_WALL_Z).  F2 keeps the F1 sets: one F2 board texture is in none of
        # the user's archives (Dubai's finding); modes Bahrain has no set for take the nearest one.
        ('    "objects_garages_f1": DEC / "pkg" / "bahrain_f1__bahrain-objects_garages_f1.layer",\n}',
         '    "objects_garages_f1": DEC / "pkg" / "bahrain_f1__bahrain-objects_garages_f1.layer",\n'
         + "".join(f'    "objects_garages_{m}": DEC / "pkg" / "bahrain_{m}__bahrain-objects_garages_{m}.layer",\n'
                   for m in ("f1_26_myteam", "f1_myteam", "classic", "f1_previous_story")) + "}", 1),
        ('MODE_GARAGES = {"f1_26": "objects_garages_f1_26", "f1_26_myteam": "objects_garages_f1_26",\n'
         '                "f2_26": "objects_garages_f1_26", "f1": "objects_garages_f1", "f1_myteam": "objects_garages_f1",\n'
         '                "f2": "objects_garages_f1", "classic": "objects_garages_f1"}',
         'MODE_GARAGES = {"f1_26": "objects_garages_f1_26", "f1_26_myteam": "objects_garages_f1_26_myteam",\n'
         '                "f2_26": "objects_garages_f1_26", "f1": "objects_garages_f1", "f1_myteam": "objects_garages_f1_myteam",\n'
         '                "f2": "objects_garages_f1", "classic": "objects_garages_classic",\n'
         '                "f1_previous_story": "objects_garages_f1_previous_story", "f1_story": "objects_garages_f1",\n'
         '                "f2_previous": "objects_garages_f1", "f1_previous_myteam": "objects_garages_f1_myteam"}', 1),
    ],
    "kuwaitpkg.stockbundle": [      # 0.26: the mode archives hold their sets' liveries, boards and decals
        ('           ("batch2", "wep/bahrain_common.erp")]',
         '           ("batch2", "wep/bahrain_common.erp")] + [("batch1", f"wep/bahrain_{m}.erp") for m in\n'
         '           ("f1_26_myteam", "f1_myteam", "classic", "f1_previous_story")]', 1),
    ],
    "trackgen.builder": [                                         # collision road refined where it folds
        ("        v, f, uv = sweep(fr.p[idx], fr.n[idx], profc, fr.s[idx], closed_path=True, period=self.tr.length,\n"
         "                         u_coords=uc)\n",
         "        v, f, uv, _crep = __import__('collision_rows').road(fr, self.hl, self.hr, self.road_h, nseg, stride,\n"
         "            float(self.cfg['collision'].get('fold_tol_m', 0)), sweep, self.tr.length,\n"
         "            int(self.cfg['collision'].get('fold_stride', 1)),\n"
         "            bool(self.cfg['collision'].get('fold_lateral', True)),\n"
         "            int(self.cfg['collision'].get('lateral_strips', 0)),\n"
         "            float(self.cfg['collision'].get('sag_tol_m', 0)))\n"
         "        print('collision road:', _crep, file=__import__('sys').stderr)\n", 1),
        ("        return z + self.camber(d) - self.bank_slope(k) * d\n",
         "        return z + self.camber(d) + k * d      # Aragon: k is the station's EA crossfall (ea_road.py)\n", 1),
        # 0.41 (the user: "the pit entry is sooo tight I can barely squeeze in"): trackgen stood its pit wall wherever the
        # lane is 1.5-25 m off the road, from s_pit 228: 74 m before Fenryr's own pit wall (concwall, s_pit 305), where
        # his layout has paint and lines.  With his entry barrier 3.1-3.7 m on the other side the mouth was 4-5 m
        # (Kyalami's narrowest 7.5 m).  pit.wall_from_s_m / wall_to_s_m: our pit wall only within that stretch
        ('            wall_ok = (gap_road > 1.5) & (gap_road < float(pc.get("wall_max_gap_m", 25.0)))\n',
         '            wall_ok = (gap_road > 1.5) & (gap_road < float(pc.get("wall_max_gap_m", 25.0))) \\\n'
         '                & (seg >= float(pc.get("wall_from_s_m", -1e9))) & (seg <= float(pc.get("wall_to_s_m", 1e9)))\n', 1),
        # 0.43 (the user: "if it's a kerb then there should be a kerb on the other side; if it's a track limit line, a line
        # on the opposite side"): kerbs.mirror_outside: the outside kerb covers exactly the inside kerb's stretch
        ("                                 s1=a + float(ins[\"to_exit_frac\"]) * (x - a)))\n",
         "                                 s1=a + float(ins[\"to_exit_frac\"]) * (x - a)))\n"
         "                if ov.get(\"mirror_outside\", kc.get(\"mirror_outside\")):\n"
         "                    segs.append(dict(base, role=\"outside_mirror\", side=-sin, s0=segs[-1][\"s0\"], s1=segs[-1][\"s1\"], profile=kc.get(\"mirror_profile\", base[\"profile\"])))\n", 1),
    ],
    # Chang B1 (track only): dressing's own EA trees stay (Aragón set TREE_TARGET 0 for Fenryr's tree positions), and
    # soundzones reads them from the speedtrees layer: both Aragón edits are left out until the AC scenery build
    "kuwaitpkg.dressing": [         # Chang B1 (lesson 20): Buriram is not a desert: EA's palms only, no mesquite; and
        # no tree inside the track-space (lint scene.drivable: 89 at 18 m, the track-space reaches 25-30 m past the edge)
        ("DESERT_PALM_SHARE = 0.3", "DESERT_PALM_SHARE = 1.0", 1),
        ("TREE_BAND_M = (18.0, 170.0)", "TREE_BAND_M = (30.0, 170.0)", 1),
        # B2 (lesson 26): Chang's trees are EA's at Mitja Bonca's tree positions (ea_trees.py, CHANG_EA_TREES=1): none of
        # dressing's own scattered on open ground (Aragón 0.32)
        ("TREE_TARGET = 600", "TREE_TARGET = 0 if __import__('os').environ.get('CHANG_EA_TREES') == '1' else 600", 1),
    ],
    "kuwaitpkg.podiumbase": [
        # Chang B2 (lesson 33): EA's podium stands north of his pit building, in the open (lesson 29), at racescenes'
        # --podium-face; podiumbase looked for a collision wall beside it (B1: trackgen's, 23.7 m) and found none.  With
        # CHANG_PODIUM_FACE_M the cabin's back stands at that distance from the lane, as racescenes put the podium
        ("    for d in np.arange(2.0, reach, 0.1):",
         "    import os\n    if os.environ.get('CHANG_PODIUM_FACE_M'):\n        return float(os.environ['CHANG_PODIUM_FACE_M'])\n"
         "    for d in np.arange(2.0, reach, 0.1):", 1),
    ],
    "kuwaitpkg.collision": [
        # Chang (lesson 22): the apron is drawn in EA's grass (tg_run CHANG_GRASS_GROUND) and Buriram is lawn past its
        # run-off: its physics is EA's grass too (KMT's "desert sand" stand-in, loose surface = gravel, is Kuwait's)
        ('    "COL_Terrain": "HDG+",', '    "COL_Terrain": "GRS+",', 1),
        # (lesson 22) the decimated terrain keeps its border: free, it pulled back from the grass band's outer edge where
        # the band ends at a wall (2 holes, 0.28-0.33 m2, at the wall's foot)
        ('FREE_BORDER_OBJECTS = {"COL_Terrain"}', 'FREE_BORDER_OBJECTS = set()', 1),
        # 0.27: the road's edges are skirted only where KMT's gap probe finds a slot (as kerbs and
        # run-off already are): trackgen's road and kerbs share their edge, so 10,652 skirt triangles (every 2 m row, both
        # sides) bought nothing but cells; the probe still skirts any edge with no surface within 3 cm past it
        ('WELD_ALL_EDGES = {"COL_Pit", "COL_Road"}', 'WELD_ALL_EDGES = {"COL_Pit"}', 1),
        # the hidden floor 3 cm under the corridor: rows every 10 m, not 8 (995 cells, not 1,004).  Proved: the top surface
        # over the corridor (100,377 points, 1 m x 1 m, +-9 m) matches the 8 m build within 0.5 mm except 2 points where the
        # 8 m floor stood 8 mm proud (s 559, 5 m left); docs/LESSONS_ARAGON.md §27
        ("CORRIDOR_STEP = 8.0 ", "CORRIDOR_STEP = 10.0 ", 1),
    ],
    "kuwaitpkg.route4": [
        ("APO_PART, APO_TOTAL = 26214400, 485948086", None, 1),       # filled in lazily (needs the parts)
    ],
    # 0.27: EA's road cross-section (tools/chang/ea_road.py): every station carries a crossfall `xf` beside its
    # curvature, and every road height is z + xf * d (the crown's crossfall is set to 0 in aragon.yaml)
    "trackgen.centerline": [
        ("    heading: np.ndarray    # (n,) radians, atan2 of tangent\n",
         "    heading: np.ndarray    # (n,) radians, atan2 of tangent\n    xf: np.ndarray = None  # Aragon: EA crossfall\n", 1),
        ("        return Frames(s=s, p=p, t=cs, n=nrm, k=k, heading=np.arctan2(cs[:, 1], cs[:, 0]))",
         "        xf = _periodic_interp(s, self.s_dense, __import__('ea_road').crossfall(self), self.length)\n"
         "        return Frames(s=s, p=p, t=cs, n=nrm, k=k, heading=np.arctan2(cs[:, 1], cs[:, 0]), xf=xf)", 1),
    ],
}


REGEX_EDITS = {   # module -> [(pattern, replacement, minimum matches)]
    "trackgen.builder": [(r"(road_h\([^\n]*?\b(?:fr|f|f1|fx))\.k\b", r"\1.xf", 9)],
    "trackgen.gamedata": [(r"(road_h\([^\n]*?\bf)\.k\b", r"\1.xf", 1)],
}


def edit_source(name: str, src: str) -> str:
    import re as _re
    for pat, rep, least in REGEX_EDITS.get(name, []):
        src, n = _re.subn(pat, rep, src)
        if n < least:
            raise RuntimeError(f"{name}: expected >= {least} x {pat!r}, found {n}: review tools/chang/kmt_run.py")
    for mod in ("*", name):
        for old, new, count in EDITS.get(mod, []):
            n = src.count(old)
            if mod == "*" and n == 0:
                continue
            if count != "*" and n != count:
                raise RuntimeError(f"{name}: expected {count} x {old!r}, found {n}: the Kuwait repo changed, "
                                   "review tools/chang/kmt_run.py")
            if new is None and name == "kuwaitpkg.route4":
                new = f"APO_PART, APO_TOTAL = 26214400, {_autopolis_size()}"
            src = src.replace(old, new)
    return src


class _Loader(importlib.machinery.SourceFileLoader):
    def get_data(self, path):
        data = super().get_data(path)
        if str(path).endswith(".py"):
            return edit_source(self.name, data.decode("utf-8")).encode("utf-8")
        return data

    def path_stats(self, path):            # no bytecode cache for edited sources
        raise OSError


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if not fullname.startswith(("kuwaitpkg.", "camtrack.", "trackgen.")) and fullname != "bakes_gen":
            return None
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if spec is None or not str(spec.origin).endswith(".py"):
            return spec
        spec.loader = _Loader(fullname, spec.origin)
        return spec


def install() -> None:
    if not any(isinstance(f, _Finder) for f in sys.meta_path):
        sys.meta_path.insert(0, _Finder())
    sys.dont_write_bytecode = True


def main():
    install()
    mod = sys.argv[1]
    sys.argv = [mod] + sys.argv[2:]
    runpy.run_module(mod, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main()
