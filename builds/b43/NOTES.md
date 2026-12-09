# B4.3: Chang International Circuit 1.3.3 (9 Dec 2026)

**The question:** does 0.65 deploy and 0.3 derate end most of the lift-and-coast while giving up less pace than
1.3.2 (lesson 39)?

- **File:** `Chang International Circuit - 1.3.3_PRIVATE.swoftyaddon`. It is private and not in git.
- **Size:** 354,170,688 bytes.
- **sha256:** `8abc25ea75020e6710dce090e620a2a2442bce5552bf1c0d17e043b7287ef312`
- **Split:** none, because the file is under 400 MiB.
- **Base track file:** `buriram.erp`. It is 1.3.1's byte for byte, sha256
  `6b3e778fc77bda9e902502bb15d95e0682743f098554c149e4bc0589839c5289`, and is kept in `work/a1/final_b43`.
- **Only change:** the manifest's `ers`: `MediumDeployFactor` 0.65 and `MediumDerateFactor` 0.3. 1.3.1 had 0.7 and
  0.2.
- **Built by:** `make_swofty_chang.py work/a1/final_b43 builds/b43 1.3.3 addon/README.txt`.

Windows check:

    certutil -hashfile "Chang International Circuit - 1.3.3_PRIVATE.swoftyaddon" SHA256

| Medium deploy / derate | Net per lap | Est. lap time vs 1.3.1 |
|---|---|---|
| 0.7 / 0.2 (1.3.1) | +0.05 MJ | 0 |
| 0.6 / 0.2 (1.3.2) | +0.96 MJ | +0.70 s |
| 0.65 / 0.3 (1.3.3) | +0.76 MJ | +0.41 s |

To confirm: a recorded race. Look at your battery at each lap's start, and at the AI's laps 2-5 against 1.1.0's.
