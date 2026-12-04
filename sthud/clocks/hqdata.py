"""Haikyuu teams and the script of a full match."""
import random


# R = libero / receiver, T = setter, A = attackers   (name, jersey number, hair colour); None = unnamed
HQ_TEAMS = {
    "karasuno": dict(name="Karasuno", short="KAR", jersey="#3a4055", trim="#f97316",
                     R=("Nishinoya", 4, "#34343c"), T=("Kageyama", 9, "#15151d"),
                     A=[("Hinata", 10, "#e8731a"), ("Asahi", 3, "#6b4a2b"), ("Tanaka", 5, "#202028"),
                        ("Tsukishima", 11, "#e6d27a")]),
    "nekoma": dict(name="Nekoma", short="NEK", jersey="#d03030", trim="#111111",
                   R=("Yaku", 2, "#7a5a36"), T=("Kenma", 5, "#d9b36a"),
                   A=[("Kuroo", 1, "#16161c"), ("Lev", 10, "#cfd2d8"), ("Kai", 3, "#2a2a30")]),
    "aoba": dict(name="Aoba Johsai", short="AOB", jersey="#2cb8b0", trim="#ffffff",
                 R=("Watari", 6, "#6b4a2b"), T=("Oikawa", 1, "#6b4a2b"),
                 A=[("Iwaizumi", 4, "#1c1c24"), ("Kindaichi", 2, "#1c1c24"), ("Hanamaki", 5, "#d6a07a"),
                    ("Matsukawa", 3, "#2a2a30")]),
    "shiratorizawa": dict(name="Shiratorizawa", short="SHI", jersey="#7b3fd1", trim="#f5f5f5",
                          R=("Yamagata", 16, "#4a3b2a"), T=("Shirabu", 5, "#7a5a3a"),
                          A=[("Ushijima", 1, "#6b3f1f"), ("Tendo", 7, "#c0392b"), ("Goshiki", 12, "#2a2a30"),
                             ("Semi", 2, "#8a8a92")]),
    "fukurodani": dict(name="Fukurodani", short="FUK", jersey="#e7e7ef", trim="#111111",
                       R=("Komi", 2, "#4a3b2a"), T=("Akaashi", 5, "#17171f"),
                       A=[("Bokuto", 4, "#d6d6de"), ("Konoha", 3, "#2a2a30"), ("Washio", 7, "#17171f")]),
    "inarizaki": dict(name="Inarizaki", short="INA", jersey="#4b4b58", trim="#ffffff",
                      R=("Osamu", 6, "#8c8c95"), T=("Atsumu", 5, "#e5d27d"),
                      A=[("Suna", 10, "#2a2a30"), ("Kita", 1, "#17171f"), ("Omimi", 7, "#2a2a30"),
                         ("Aran", 3, "#2a2a30")]),
    "itachiyama": dict(name="Itachiyama", short="ITA", jersey="#2f6fd6", trim="#ffffff",
                       R=("Komori", 2, "#2a2a30"), T=(None, 3, "#2a2a30"),
                       A=[("Sakusa", 11, "#17171f"), (None, 7, "#3a2a1a")]),
    "datekou": dict(name="Date Tech", short="DAT", jersey="#238a5c", trim="#facc15",
                    R=(None, 6, "#2a2a30"), T=("Moniwa", 2, "#6b4a2b"),
                    A=[("Aone", 4, "#17171f"), ("Futakuchi", 3, "#8a6a3a"), ("Kamasaki", 5, "#2a2a30")]),
    "johzenji": dict(name="Johzenji", short="JOH", jersey="#f2b705", trim="#111111",
                     R=(None, 5, "#2a2a30"), T=(None, 2, "#3a2a1a"),
                     A=[("Terushima", 4, "#e8d36a"), (None, 7, "#2a2a30")]),
    "kamomedai": dict(name="Kamomedai", short="KAM", jersey="#3a9ad5", trim="#ffffff",
                      R=(None, 4, "#2a2a30"), T=(None, 2, "#3a2a1a"),
                      A=[("Hoshiumi", 1, "#e9e9ef"), (None, 5, "#2a2a30")]),
}


HQ_TOURS = ["Inter-High Prelims", "Miyagi Prefectural", "Spring High Qualifiers", "Inter-High Nationals",
            "Spring High Nationals", "Tokyo Training Camp", "Kanto Invitational", "Golden Week Cup"]


HQ_ROUNDS = ["Round of 16", "Quarter-final", "Semi-final", "Final", "Group stage"]


# pose window per kind: seconds before / after the ball contact
HQ_WIN = {"serve": (0.9, 0.9), "receive": (0.55, 0.55), "set": (0.55, 0.55), "spike": (1.0, 1.0), "block": (0.55, 0.55)}


def valid_hq_match(m):
    return (isinstance(m, dict) and m.get("a") in HQ_TEAMS and m.get("b") in HQ_TEAMS and m["a"] != m["b"]
            and m.get("winner") in (0, 1) and isinstance(m.get("seed"), int) and isinstance(m.get("tour"), str)
            and m.get("first") in (0, 1))


def new_hq_match(last=None):
    """Draw today's fixture: two teams, a tournament, a round and (secretly) the winner."""
    last = last or {}
    rng = random.Random()
    a, b = rng.sample(list(HQ_TEAMS), 2)
    tours = [t for t in HQ_TOURS if t != last.get("tour")] or HQ_TOURS
    tour = rng.choice(tours)
    rnd = "Practice match" if "Camp" in tour else rng.choice(HQ_ROUNDS)
    win = rng.randrange(2)
    if (a, b)[win] == last.get("winner"):                     # a different champion than the last match
        win = 1 - win
    return {"a": a, "b": b, "tour": tour, "round": rnd, "winner": win, "seed": rng.getrandbits(31),
            "first": rng.randrange(2)}


def _hq_run(rng, nw, nl):
    """Order of nw winner points and nl loser points, with streaks.  True = winner's point."""
    out, last = [], None
    while nw > 0 and nl > 0:
        p = nw / (nw + nl)
        if last is not None:
            p += 0.18 if last else -0.18
        x = rng.random() < min(0.92, max(0.08, p))
        out.append(x)
        last = x
        if x:
            nw -= 1
        else:
            nl -= 1
    return out + [True] * nw + [False] * nl


def _hq_set(rng, T):
    """One set to T points (win by 2): the point-by-point list, True = the set winner scores."""
    if rng.random() < 0.16:                                   # deuce
        seq = _hq_run(rng, T - 1, T - 1)
        for _ in range(rng.randint(0, 2)):
            seq += [True, False]
        return seq + [True, True]
    lo = max(6, int(T * 0.40))
    lose = int(rng.triangular(lo, T - 2, T - 5))
    return _hq_run(rng, T - 1, max(0, min(T - 2, lose))) + [True]


def build_hq_script(m):
    """The whole match, point by point, and the progress (0..1) at which each point is scored.
    Returns {pts[i] = side who wins point i, states[i] = score after i points, thr[i], total}.
    states[i] = (sets_a, sets_b, pts_a, pts_b, set_index, set_just_finished)"""
    rng = random.Random(m["seed"])
    win = m["winner"]
    if rng.random() < 0.55:
        sets = [(win, 25), (win, 25)]
    else:
        sets = [(win, 25), (1 - win, 25), (win, 15)] if rng.random() < 0.5 else [(1 - win, 25), (win, 25), (win, 15)]
    pts, states, brk = [], [(0, 0, 0, 0, 0, False)], []
    sa = sb = 0
    for si, (sw, T) in enumerate(sets):
        pa = pb = 0
        seq = _hq_set(rng, T)
        for k, x in enumerate(seq):
            s = sw if x else 1 - sw
            pts.append(s)
            if s == 0:
                pa += 1
            else:
                pb += 1
            last = k == len(seq) - 1
            if last:
                if sw == 0:
                    sa += 1
                else:
                    sb += 1
            states.append((sa, sb, pa, pb, si, last))
            brk.append(last)
    gaps = [0.45 + rng.random() ** 2 * 1.7 + (1.2 if b else 0.0) for b in brk]
    tot, acc, thr = sum(gaps), 0.0, []
    for g in gaps:
        acc += g
        thr.append(acc / tot)
    thr[-1] = 1.0
    return {"pts": pts, "states": states, "thr": thr, "total": len(pts)}


def _hq_ray(cx, cy, dx, dy, x0, y0, x1, y1):
    """How far a ray from (cx, cy) along (dx, dy) runs before it leaves the rectangle."""
    s = 1e9
    if dx > 1e-9:
        s = min(s, (x1 - cx) / dx)
    elif dx < -1e-9:
        s = min(s, (x0 - cx) / dx)
    if dy > 1e-9:
        s = min(s, (y1 - cy) / dy)
    elif dy < -1e-9:
        s = min(s, (y0 - cy) / dy)
    return max(0.0, s)


def _hq_mix(a, b, k):
    """Blend two pose dicts (numbers and (x, y) tuples)."""
    out = {}
    for key in set(a) | set(b):
        va, vb = a.get(key), b.get(key)
        if va is None or vb is None:
            out[key] = vb if vb is not None else va
        elif isinstance(va, tuple):
            out[key] = (va[0] + (vb[0] - va[0]) * k, va[1] + (vb[1] - va[1]) * k)
        else:
            out[key] = va + (vb - va) * k
    return out


def _hqc(kind, side, role, T, xb):
    lead, tail = HQ_WIN[kind]
    return {"kind": kind, "side": side, "role": role, "T": T, "xb": xb, "lead": lead, "tail": tail, "fl": None}


def _hq_par(p0, p1, T0, T1, ap):
    return {"k": "par", "x0": p0[0], "y0": p0[1], "x1": p1[0], "y1": p1[1], "T0": T0, "T1": T1, "ap": ap}


def _hq_bez(p0, p1, ctrl, T0, T1):
    return {"k": "bez", "x0": p0[0], "y0": p0[1], "x1": p1[0], "y1": p1[1], "cx": ctrl[0], "cy": ctrl[1],
            "T0": T0, "T1": T1}


def _hq_drop(p0, p1, T0, T1):
    return {"k": "drop", "x0": p0[0], "y0": p0[1], "x1": p1[0], "y1": p1[1], "T0": T0, "T1": T1}


def _hq_eval(fl, t):
    s = max(0.0, min(1.0, (t - fl["T0"]) / max(1e-6, fl["T1"] - fl["T0"])))
    if fl["k"] == "bez":
        a = (1 - s) ** 2
        b = 2 * (1 - s) * s
        c2 = s * s
        return a * fl["x0"] + b * fl["cx"] + c2 * fl["x1"], a * fl["y0"] + b * fl["cy"] + c2 * fl["y1"]
    if fl["k"] == "drop":
        return fl["x0"] + (fl["x1"] - fl["x0"]) * s, fl["y0"] + (fl["y1"] - fl["y0"]) * s * s
    return (fl["x0"] + (fl["x1"] - fl["x0"]) * s,
            fl["y0"] + (fl["y1"] - fl["y0"]) * s - fl["ap"] * 4 * s * (1 - s))
