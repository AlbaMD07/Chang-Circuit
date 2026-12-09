"""The pit exit's last bend (lesson 43), shared by pit_limiter_ea.py and audit/exit_bend_gate.py."""
import numpy as np

BEND_WIN_M = 20.0          # heading change measured over this
BEND_DEG = 8.0             # ... more than this (radius under ~145 m) is a bend
EXIT_MARGIN_M = 20.0


def exit_bend_end(pk, b1, s_hand):
    """pit_1 metres where the last bend between the last box and the hand-over ends (None if there is none)."""
    P = np.asarray(pk)[:, [0, 2]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.arange(0, s[-1], 1.0)
    X = np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]
    h = np.unwrap(np.arctan2(*np.gradient(X, axis=0).T[::-1]))
    w = int(BEND_WIN_M)
    turn = np.degrees(np.abs(h[w:] - h[:-w]))
    mid = q[:-w] + BEND_WIN_M / 2
    bend = (turn > BEND_DEG) & (mid > b1) & (mid < s_hand)
    if not bend.any():
        return None, 0.0
    j = np.flatnonzero(bend)
    return float(mid[j[-1]] + BEND_WIN_M / 2), float(np.degrees(abs(h[min(int(mid[j[-1]] + w), len(h) - 1)] - h[int(mid[j[0]] - w / 2)])))
