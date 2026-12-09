# B4.4: Chang International Circuit 1.3.4 (9 Dec 2026)

**The question:** do cars leaving the pits now take the exit road's bend behind T1 (lesson 43)?

- **File:** `Chang International Circuit - 1.3.4_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 353,714,537 bytes.
- **sha256:** `f3f0c394461a15cbf9d3d1fe91db74aba5d36e257f42accedc8a555c4914051e`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`, sha256 `55e4b739a03b51a6a17bb3582e40cf957687db9e1dd0e77871e86888e7659d96`, kept in
  `work/a1/final_b44`.
- **Only change, on 1.3.3's package** (`b44_patch.sh`):
  - the pit limit (`pit_limiter_on`) ends at pit_1 s 1018, which was s 758. That is 20 m past the exit road's 89°
    bend (s 900-998);
  - the pit-exit zone starts there;
  - the end-of-limit board moved 228 m to match;
  - the AI's pit blocks were driven again through the new limit.
  The manifest (ERS 0.65 / 0.3) is 1.3.3's byte for byte.
- **Effect:** the lane takes 47.6 s, which was 42.4 s. Pit loss is 20.1 s, which was 14.9 s (EA's range: 12.4-28.4 s).
- **Gates:** every gate passes, including the new `exit_bend_gate` (1.3.3 fails it and B1 passes it). Lint shows 0 FAIL
  and 1 WARN (`line_jogs`, as before). Also passed: pace, `pit_system` (25 paths), `lane_gate`, `pkg_audit` and
  origin.
- **Built by:** `make_swofty_chang.py work/a1/final_b44 builds/b44 1.3.4 addon/README.txt`.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.3.4_PRIVATE.swoftyaddon" SHA256

**To confirm:** pit once in a race. The car should come out at 80 km/h through the bend and hand you control after it.
Watch for AI cars stopping or being reset at T1 after their stops.
