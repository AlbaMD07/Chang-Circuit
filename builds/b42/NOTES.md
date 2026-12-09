# B4.2: Chang International Circuit 1.3.2 (9 Dec 2026)

**The question:** does a lower medium deploy end the lift-and-coast to recharge (the user: "lower the deploy energy
rate so I don't have to LICO as much")?

- **File:** `Chang International Circuit - 1.3.2_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 354,170,269 bytes.
- **sha256:** `98a3ba871a60c48beaf1bed8d8cfe765d791cbc191271a5d1af4ae8ba5db11ee`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`. It is 1.3.1's byte for byte, sha256
  `6b3e778fc77bda9e902502bb15d95e0682743f098554c149e4bc0589839c5289`, and is kept in `work/a1/final_b42`.
- **Only change:** the manifest's `ers.MediumDeployFactor`, 0.7 -> 0.6 (lesson 38).
- **Built by:** `make_swofty_chang.py work/a1/final_b42 builds/b42 1.3.2 addon/README.txt`.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.3.2_PRIVATE.swoftyaddon" SHA256

| Medium deploy | Deploy per lap | Net per lap (AI race lap, medium all lap) |
|---|---|---|
| 0.7 (1.3.1) | 5.54 MJ | +0.05 MJ |
| 0.6 (1.3.2) | 4.67 MJ | +0.96 MJ |

The gates are 1.3.1's, since the track file is the same. To confirm in game: a recorded race, battery at the start of
each lap.
