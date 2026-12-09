Chang International Circuit (Buriram, Thailand) for F1 25, 2026 season pack: Swofty addon
=========================================================================================

PRIVATE: for the owner's personal use only. Do not share or publish.

Credits
- Track: Mitja Bonca's Assetto Corsa "chang" (0.82), used privately (the readme asks for approval before conversion).
- EA-standard edition: rebuilt with the Kuwait Motor Town, Dubai Autodrome, MotorLand Aragon and Delhi toolchains,
  judged against EA's stock tracks.

Install
1. Add this .swoftyaddon in Swofty Launcher's Addons page and enable it. Remove any earlier version first: two
   versions share the code "buriram" and Swofty's build fails ("track ... is added twice").
2. The track code is Chang's own, "buriram". Back up your saves before a Career weekend: a new track code once crashed
   career weekends on another track (Kuwait). Grand Prix and Time Trial are not affected by that.

Known issues
- The pit speed limit starts later than in 1.0.0: it starts at EA's 80 sign after the pit entry bend (no line is
  painted on the road there) and ends at EA's end-of-limit sign, just past the exit road's bend behind T1.
- The walls are Chang's real barrier lines, closer to the track than 1.0.0's (a median 8 m closer where his stand first).
  Run-off you used to escape over may now end at a barrier.
- The braking cue (red) is set by the lap sim; drive braking at the start of red and send a recording to confirm or
  correct each corner.
- Chang's own podium (across the straight) is not used: EA's podium, with its ceremony, stands at the north end of the
  pit building.

Changelog
- 1.3.5 (B4.5): the AI slower. Every AI lap is 3% longer: the AI accelerates out of corners more lazily (the shape of
  Kyalami's AI, which gave the right gap at Dubai) and is a little slower everywhere else. The braking cue (red) stays
  inside EA's range at every corner (the hairpin's is unchanged; T1's comes about 18 m later, the others 5-19 m). The
  pit exit fix of 1.3.4 is kept; ERS 0.65 / 0.3 as before.
- 1.3.4 (B4.4): the pit exit. Out of the pits, the AI and your car (driven by the game until it hands you control)
  went straight on into the wall at about 220 km/h: the speed limit ended before the exit road's 90-degree bend behind
  T1 (since 1.1.0). The limit now ends 20 m past that bend, with its end board. The pit lane takes about 5 s longer
  (a stop costs about 20 s; EA's tracks 12-28 s). Nothing else changed (ERS 0.65 / 0.3 as 1.3.3).
- 1.3.3 (B4.3): ERS, the cheaper way. The race's medium deploy 0.65 (1.3.2: 0.6, 1.3.1: 0.7) and derate 0.3
  (was 0.2, EA's highest: Austria, Silverstone, Losail, Melbourne): above 270 km/h the power tapers off sooner,
  where it buys the least time. About 0.7 MJ a lap more than 1.3.1 for about half 1.3.2's lap-time cost.
  Harvest, the caps, overtake and qualifying unchanged; the track is 1.3.1's, byte for byte.
- 1.3.2 (B4.2): ERS. The race's medium deploy is lower (factor 0.7 -> 0.6, the lowest EA uses: Catalunya,
  Jeddah, Losail, Madrid), so medium uses about 0.9 MJ less a lap and the battery needs less lift and coast to
  refill. Harvest, the race and qualifying caps, overtake and qualifying deploy are unchanged; the track is
  1.3.1's, byte for byte.
- 1.3.1 (B4.1): the pit lane. 1.3.0 let the race track's area run over the pit lane (0.5-1 m from the lane's
  centre along the whole box row, and over the entry and exit), so a car in the lane could be counted on the
  circuit and in the pit lane at once, which is what made "drive out" hand back control or turn the car round on
  other tracks. Now the circuit's area stops inside the pit wall and the pit lane's starts there: no lane tarmac
  in neither, none in both, every garage, box and the safety car in the pit lane only (pit-lane checks from Brno,
  MotorLand and Dubai). The run-off left out of the circuit: 6 m2. Nothing you can see, the AI, ERS and the
  layout unchanged.
- 1.3.0 (B4): release polish. The main stand and pit building: Chang's buildings draw both sides of every face, so
  faces back to back flickered as well as faces laid on each other; every such pair now stands at least 6 cm apart
  (lessons from Kuwait and Dubai: 3 cm still flickered, 6 cm is clear), and his paddock slabs no longer lie on our
  paddock tarmac. Layered faces closer than 5 cm on the main building: 818 m2 in 1.2.0, 67 m2 now. What is left is on
  the top of the main stand, where his model stacks four or five layers within 10 cm. The run-off: 160 m2 of
  drivable run-off (in bays where a barrier steps back between two measuring points: four places round the lap, two
  of them beside the pit entry and exit) sent a car back to the track as if it had left the circuit; now it is part
  of the circuit up to the barrier (7 m2 left). AI pace, ERS, walls, layout and everything else unchanged.
- 1.2.0 (B3): from your 1.1.0 race: the AI no longer takes turn 4 too fast (its corner zone, where the AI drives
  a corner rather than a straight, ended before the corner began; it now runs through the corner's exit, as on EA's
  tracks). The flicker on the main stand and pit building: Chang's glass, wall and number panels lay 0-3 cm over the
  faces behind them, and one stand had a hidden copy 3 mm behind it; they now stand 5 cm apart (82% less layered
  surface on the main building, 93% less over the circuit). AI pace and ERS unchanged.
- 1.1.0 (B2): Chang's own scenery: the main grandstand over the pit building, the stands by the straight, the start
  gantry, the paddock and drag-strip buildings, poles, cameras and adverts (Mitja Bonca's models). Chang's walls in the
  collision with EA's barriers drawn on every wall (1.0.0's walls were not drawn: invisible walls). EA's crowd in the
  stand tiers, EA's working start lights hung from Chang's gantry, EA's trees where Chang's trees stand (palms and
  broadleaf), EA's podium clear of the pit building. Every garage's way in and out is checked clear of walls
  and barriers (25 paths).
  From your 1.0.0 drive: the AI no longer goes into T5 too fast and off (a brake line sat in T5's braking zone, where
  EA never puts one; T8 had the same and is fixed too), and the pit stop costs about 15 s instead of 31 s (the 80 km/h
  limit covered 1,073 m of Chang's long pit lane; now from 207 m before the first box to 98 m after the last, as EA's
  Bahrain).
- 1.0.0 (B1): the track at EA's standard: Chang's road, kerbs and pit lane (pits on the driver's left), the grid from
  Chang's own start line, EA's AI car model with its own line laid out from the timing line, ERS race cap 1.42 MJ/km,
  Chang's names, Thai flag and drawn menu pictures.
