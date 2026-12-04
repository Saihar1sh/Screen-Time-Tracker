"""The Haikyuu match clock."""
import math
import random
from bisect import bisect_right as _bisect_right

from .hqdata import (
    HQ_TEAMS, _hq_bez, _hq_drop, _hq_eval, _hq_mix, _hq_par, _hq_ray, _hqc, build_hq_script, new_hq_match,
    valid_hq_match,
)
from .registry import ClockSpec
from ..storage import save_prefs
from ..util import _hex_rgb, _smooth, lerp_color, star4


CLOCKS = (
    ClockSpec('hqmatch', 'Haikyuu Match', '🏆', (240, 104), 'sport',
              'A full match between two random Haikyuu teams, won exactly when your day target is met', finale='champions', order=40),
)


class AnimeMatchMixin:

    # ── today's fixture ─────────────────────────────────────────────────────
    def _ensure_hq_match(self, force=False):
        """Today's Haikyuu match: drawn once per day, stored in the day entry."""
        day = self._day
        if force or not valid_hq_match(day.get("hq_match")):
            m = new_hq_match(self.prefs.get("hq_last"))
            day["hq_match"] = m
            self.prefs["hq_last"] = {"tour": m["tour"], "winner": (m["a"], m["b"])[m["winner"]]}
            try:
                save_prefs(self.prefs)
            except Exception:
                pass
            return True
        return False

    def _hq_data(self):
        self._ensure_hq_match()
        m = self._day["hq_match"]
        key = (m["seed"], m["winner"], m["a"], m["b"])
        cache = getattr(self, "_hq_cache", None)
        if cache is None or cache[0] != key:
            cache = self._hq_cache = (key, build_hq_script(m))
        return m, cache[1]

    def reroll_hq_match(self):
        with self._lock:
            self._ensure_hq_match(force=True)
            self._anim_state.pop("hqm", None)
            self._log_event("match_reroll")
            self._persist()
        self._render_tab()

    def _hq_colors(self, m):
        ja, jb = HQ_TEAMS[m["a"]]["jersey"], HQ_TEAMS[m["b"]]["jersey"]
        ra = _hex_rgb(ja)
        if sum(abs(x - y) for x, y in zip(ra, _hex_rgb(jb))) < 150:        # too alike: B plays in its trim colour
            jb = HQ_TEAMS[m["b"]]["trim"]
            if sum(abs(x - y) for x, y in zip(ra, _hex_rgb(jb))) < 150:
                jb = "#e5e7eb" if sum(ra) < 380 else "#1f2937"
        return ja, jb

    # ── geometry ────────────────────────────────────────────────────────────
    @staticmethod
    def _hqm_geo(w, h):
        strip = max(18, int(h * 0.26))
        y0, y1 = strip, h - 1
        fy = y1 - (y1 - y0) * 0.17
        u = (fy - y0) / 47.5
        return {"w": w, "h": h, "strip": strip, "y0": y0, "y1": y1, "fy": fy, "u": u, "net": w * 0.5,
                "br": max(2.8, 3.9 * u)}

    @staticmethod
    def _hqm_dir(side):
        return 1 if side == 0 else -1

    def _hqm_home(self, G, side, role):
        off = {"T": 0.115, "A": 0.245, "R": 0.40}[role]
        return G["net"] - self._hqm_dir(side) * off * G["w"]

    def _hqm_cpt(self, G, kind, side, xb):
        """Where the ball is when a player of that kind touches it (body at xb)."""
        d, u, fy = self._hqm_dir(side), G["u"], G["fy"]
        if kind == "receive":
            return xb + d * 7.0 * u, fy - 14.5 * u
        if kind == "set":
            return xb + d * 3.0 * u, fy - 37.5 * u
        if kind == "spike":
            return xb + d * 7.0 * u, fy - 43.0 * u
        if kind == "serve":
            return xb + d * 4.5 * u, fy - 37.0 * u
        return G["net"] - d * 1.0 * u, fy - 37.0 * u                       # block

    # ── the rally engine ────────────────────────────────────────────────────
    def _hqm_start(self, st, G, t):
        rng = st["rng"]
        side = st["server"]
        st["scored"], st["win_side"] = False, None
        st["att"] = {s: rng.randrange(len(HQ_TEAMS[st["tk"][s]]["A"])) for s in (0, 1)}
        xs = G["net"] - self._hqm_dir(side) * 0.47 * G["w"]
        st["cs"] = [_hqc("serve", side, "R", t + 2.0, xs)]

    def _hqm_extend(self, st, G, M, scr, tgt):
        """Plan the next ball contact (random!) - or the point that ends the rally."""
        cs, rng = st["cs"], st["rng"]
        last = cs[-1]
        u, fy, w, net = G["u"], G["fy"], G["w"], G["net"]
        kind, Y = last["kind"], last["side"]
        X = 1 - Y
        dY, dX = self._hqm_dir(Y), self._hqm_dir(X)
        pending = st["shown"] < tgt
        wside = scr["pts"][st["shown"]] if pending else None
        T = last["T"]
        P0 = self._hqm_cpt(G, kind, Y, last["xb"])
        floor = fy + 1.2 * u

        if kind == "serve":
            T1 = T + rng.uniform(1.05, 1.25)
            if pending and wside == Y and rng.random() < 0.2:                  # service ace
                land = (net - dX * rng.uniform(0.18, 0.42) * w, floor)
                last["fl"] = _hq_par(P0, land, T, T1, 22 * u)
                last["term"] = {"winner": Y, "T": T1, "p": land}
                return
            xb = net - dX * rng.uniform(0.37, 0.45) * w
            last["fl"] = _hq_par(P0, self._hqm_cpt(G, "receive", X, xb), T, T1, rng.uniform(20, 28) * u)
            cs.append(_hqc("receive", X, "R", T1, xb))
        elif kind == "receive":
            T1 = T + rng.uniform(0.85, 1.1)
            xb = self._hqm_home(G, Y, "T")
            last["fl"] = _hq_par(P0, self._hqm_cpt(G, "set", Y, xb), T, T1, rng.uniform(10, 16) * u)
            cs.append(_hqc("set", Y, "T", T1, xb))
        elif kind == "set":
            quick = rng.random() < 0.3
            T1 = T + (0.6 if quick else rng.uniform(0.8, 0.95))
            xb = net - dY * rng.uniform(0.20, 0.29) * w + dY * 1.1 * u
            last["fl"] = _hq_par(P0, self._hqm_cpt(G, "spike", Y, xb), T, T1, (4 if quick else rng.uniform(5, 10)) * u)
            cs.append(_hqc("spike", Y, "A", T1, xb))
        elif kind == "spike":
            blk_x = net - dX * 6.0 * u
            Bk = self._hqm_cpt(G, "block", X, blk_x)
            if pending and wside == Y:                                          # a clean kill
                L = (net - dX * rng.uniform(0.10, 0.42) * w, floor)
                T1 = T + rng.uniform(0.38, 0.48)
                last["fl"] = _hq_bez(P0, L, ((P0[0] + L[0]) / 2, P0[1] - 9 * u), T, T1)
                last["term"] = {"winner": Y, "T": T1, "p": L}
            elif pending and wside == X:                                        # stuffed at the net
                last["fl"] = _hq_par(P0, Bk, T, T + 0.2, 0)
                blk = _hqc("block", X, "T", T + 0.2, blk_x)
                L = (net - dY * 0.07 * w, floor)
                blk["fl"] = _hq_drop(Bk, L, T + 0.2, T + 0.52)
                blk["term"] = {"winner": X, "T": T + 0.52, "p": L}
                cs.append(blk)
            else:
                r = rng.random()
                if r < 0.22:                                                    # block touch -> cover
                    last["fl"] = _hq_par(P0, Bk, T, T + 0.2, 0)
                    blk = _hqc("block", X, "T", T + 0.2, blk_x)
                    xbc = net - dY * rng.uniform(0.37, 0.44) * w
                    T2 = T + 0.2 + rng.uniform(0.85, 1.0)
                    blk["fl"] = _hq_par(Bk, self._hqm_cpt(G, "receive", Y, xbc), T + 0.2, T2, rng.uniform(14, 22) * u)
                    cs.append(blk)
                    cs.append(_hqc("receive", Y, "R", T2, xbc))
                else:
                    dink = r > 0.86
                    xbd = net - dX * (rng.uniform(0.14, 0.19) if dink else rng.uniform(0.37, 0.46)) * w
                    Cd = self._hqm_cpt(G, "receive", X, xbd)
                    if dink:
                        T1 = T + rng.uniform(0.8, 0.95)
                        last["fl"] = _hq_par(P0, Cd, T, T1, 12 * u)
                    else:
                        T1 = T + rng.uniform(0.42, 0.58)
                        last["fl"] = _hq_bez(P0, Cd, ((P0[0] + Cd[0]) / 2, P0[1] - 9 * u), T, T1)
                    cs.append(_hqc("receive", X, "R", T1, xbd))
        else:                                                                   # a block with a planned follow-up
            return

    def _hqm_init(self, key, M, scr, tgt, t):
        rng = random.Random()
        shown = tgt
        total = scr["total"]
        server = scr["pts"][shown - 1] if 0 < shown <= total else M["first"]
        return {"key": key, "rng": rng, "shown": shown, "scored": False, "cs": [], "server": server,
                "T_next": t, "final": shown >= total, "flash": None, "banner": None, "cine": None,
                "cine_next": t + rng.uniform(8, 18), "att": {0: 0, 1: 0}, "win_side": None,
                "tk": (M["a"], M["b"]), "rest": None}

    def _hqm_step(self, st, G, M, scr, tgt, t):
        total = scr["total"]
        if st["shown"] > tgt:                                  # progress went backwards (reset day / new match)
            st.update(shown=tgt, cs=[], scored=False, final=tgt >= total, T_next=t, cine=None)
        if st["shown"] >= total:
            st["final"] = True
            return
        if tgt - st["shown"] > 3:                              # far behind (e.g. after sleep): skip ahead
            st.update(shown=tgt - 1, cs=[], scored=False, T_next=t)
        cs = st["cs"]
        if not cs or (st["scored"] and t >= st["T_next"]):
            self._hqm_start(st, G, t)
            cs = st["cs"]
        guard = 0
        while not cs[-1].get("term") and cs[-1]["T"] < t + 3.4 and guard < 14:
            self._hqm_extend(st, G, M, scr, tgt)
            guard += 1
        term = cs[-1].get("term")
        if term and not st["scored"] and t >= term["T"]:      # the ball has landed: the scoreboard moves
            win = scr["pts"][st["shown"]]
            st["scored"], st["shown"], st["server"], st["win_side"] = True, st["shown"] + 1, win, win
            st["flash"] = (t, win)
            st["T_land"] = term["T"]
            st["rest"] = term["p"]
            state = scr["states"][st["shown"]]
            st["T_next"] = term["T"] + (3.6 if state[5] else 2.0)
            if st["shown"] >= total:
                st["final"] = True
            elif state[5]:
                st["banner"] = (t, f"SET {state[4] + 1}  ·  {HQ_TEAMS[st['tk'][win]]['short']}")

    # ── ball and poses ──────────────────────────────────────────────────────
    def _hqm_ball_pos(self, st, G, t):
        cs, u, fy = st["cs"], G["u"], G["fy"]
        floor = fy + 1.2 * u
        if st["final"] and (not cs or not cs[-1].get("term")):
            rest = st.get("rest") or (G["net"] - self._hqm_dir(1 - (st["win_side"] or 0)) * 0.2 * G["w"], floor)
            return rest
        if not cs:
            return None
        first = cs[0]
        if first["kind"] == "serve" and t < first["T"]:
            d = self._hqm_dir(first["side"])
            hand = (first["xb"] + d * 3.0 * u, fy - 26.0 * u)
            if t < first["T"] - 0.85:
                return hand[0], hand[1] + 1.0 * u * math.sin(t * 3)
            s = (t - (first["T"] - 0.85)) / 0.85
            cp = self._hqm_cpt(G, "serve", first["side"], first["xb"])
            return hand[0] + (cp[0] - hand[0]) * s, hand[1] + (cp[1] - hand[1]) * s - 18 * u * 4 * s * (1 - s)
        for c in cs:
            fl = c.get("fl")
            if fl and fl["T0"] <= t <= fl["T1"]:
                return _hq_eval(fl, t)
        term = cs[-1].get("term")
        if term and t > term["T"]:                              # bounce, then rest
            tl = t - term["T"]
            lx, ly = term["p"]
            sg = 1 if cs[-1]["fl"]["x1"] >= cs[-1]["fl"]["x0"] else -1
            s = min(1.0, tl / 0.9)
            return lx + sg * 6 * u * s, ly - 8 * u * abs(math.sin(math.pi * 1.7 * s)) * (1 - s)
        last = cs[-1]
        return self._hqm_cpt(G, last["kind"], last["side"], last["xb"])

    def _hqm_pose(self, kind, p, t, ph):
        """(pose kwargs for _hq_figure, body shift in units) for an action at progress p (contact at p = 0.5)."""
        if kind == "receive":
            push = max(0.0, 1 - abs(p - 0.5) * 6.0)
            return dict(crouch=0.65 - 0.38 * push, lean=0.55 - 0.15 * push,
                        front=(7.0, -10.0 - 4.5 * push), back=(6.0, -10.5 - 4.5 * push)), 0.0
        if kind == "set":
            push = max(0.0, 1 - abs(p - 0.5) * 6.0)
            return dict(crouch=0.12 - 0.1 * push, lean=-0.05, front=(3.6, -33.0 - 2.6 * push),
                        back=(0.6, -33.4 - 2.6 * push)), 0.0
        if kind == "block":
            q = max(0.0, min(1.0, (p - 0.1) / 0.8))
            return dict(crouch=0.1, lean=0.2, jump=7.0 * 4 * q * (1 - q), front=(5.5, -35.0), back=(3.5, -36.0)), 0.0
        if kind == "serve":
            if p < 0.35:
                return dict(crouch=0.15, lean=-0.1, front=(-3.0, -27.0), back=(3.0, -29.0 - 4 * p / 0.35)), 0.0
            if p < 0.5:
                k = _smooth((p - 0.35) / 0.15)
                return dict(crouch=0.1, lean=0.1 * k, jump=1.5 * k, front=(-3.0 + 7.5 * k, -27.0 - 8.5 * k),
                            back=(3.0 - 2.0 * k, -33.0 + 7.0 * k)), 0.0
            k = _smooth((p - 0.5) / 0.5)
            return dict(crouch=0.1, lean=0.2, front=(4.5 + 0.5 * k, -35.5 + 19.5 * k), back=(1.0 - 0.5 * k, -26.0 + 12 * k)), 0.0
        # spike: run-up, jump, swing, land
        q = (p - 0.12) / 0.62
        jump = 12.0 * 4 * q * (1 - q) if 0 <= q <= 1 else 0.0
        dx = -10.0 * (1 - _smooth(p / 0.14)) + 2.0 * max(0.0, min(1.0, q))
        if p < 0.12:
            kw = dict(crouch=0.55, lean=0.45, front=(-5.0, -11.0), back=(-6.0, -10.0))
        elif p < 0.40:
            k = (p - 0.12) / 0.28
            kw = dict(crouch=0.0, lean=-0.1, jump=jump, front=(-3.5 - k, -27.0 - 4 * k), elbow_f=(-5.5, -23.0),
                      back=(4.0 + k, -27.0 - 5 * k))
        elif p < 0.50:
            k = _smooth((p - 0.40) / 0.10)
            kw = dict(crouch=0.0, lean=0.2 * k, jump=jump, front=(-4.5 + 10.0 * k, -31.0),
                      elbow_f=(-5.5 + 8.0 * k, -26.0 - 1 * k), back=(5.0 - 3 * k, -32.0 + 5 * k))
        elif p < 0.66:
            kw = dict(crouch=0.1, lean=0.5, jump=jump, front=(5.5 + 0.5 * (p - 0.5) / 0.16, -31.0 + 6 * (p - 0.5) / 0.16),
                      back=(1.0, -22.0))
        else:
            k = _smooth((p - 0.66) / 0.14)
            kw = dict(crouch=0.5 * (1 - k) + 0.25, lean=0.4, front=(5.0, -22.0 + 9 * k), back=(1.5, -20.0 + 8 * k))
        return kw, dx

    def _hqm_idle(self, role, t, ph):
        b = math.sin(t * 3.2 + ph)
        if role == "T":
            return dict(crouch=0.18 + 0.04 * b, lean=0.05, front=(3.4, -17.0), back=(0.8, -17.5))
        if role == "A":
            return dict(crouch=0.28 + 0.05 * b, lean=0.3, front=(-2.0, -12.0), back=(-4.0, -11.0))
        return dict(crouch=0.40 + 0.07 * b, lean=0.35, front=(5.5, -11.5), back=(4.5, -12.0))

    # ── drawing ─────────────────────────────────────────────────────────────
    def _hqm_arena(self, c, G, P):
        tone, w, y0, y1, fy, u, net = self._vy_tone, G["w"], G["y0"], G["y1"], G["fy"], G["u"], G["net"]
        for i in range(6):
            col = lerp_color(tone("#1a2347", P, 0.5), tone("#0b0f22", P, 0.5), i / 5)
            c.create_rectangle(0, y0 + (fy - y0) * i / 6, w, y0 + (fy - y0) * (i + 1) / 6 + 1, fill=col, outline="")
        rng = random.Random(11)
        for _ in range(34):                                                 # crowd lights
            xx, yy = rng.random() * w, y0 + 2 + rng.random() * (fy - y0) * 0.35
            c.create_oval(xx, yy, xx + 1.6, yy + 1.6, outline="",
                          fill=lerp_color(P["bg"], rng.choice((P["fg"], P["fg2"], "#ffffff")), 0.20 + 0.3 * rng.random()))
        for i in range(4):
            c.create_rectangle(0, fy + (y1 - fy) * i / 4, w, fy + (y1 - fy) * (i + 1) / 4 + 1,
                               fill=lerp_color(tone("#c98a4b", P, 0.5), tone("#7a4a22", P, 0.5), i / 3), outline="")
        for xx in range(-8, int(w) + 14, 17):
            c.create_line(xx, fy, xx - 5, y1, fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.25))
        c.create_line(0, fy + (y1 - fy) * 0.55, w, fy + (y1 - fy) * 0.55, fill=tone("#f2f2f2", P, 0.4))
        for sx in (net - 0.245 * w, net + 0.245 * w):                       # attack lines
            c.create_line(sx, fy + 1, sx, fy + (y1 - fy) * 0.55, fill=tone("#f2f2f2", P, 0.55))
        net_top = fy - 33.5 * u
        c.create_line(net, net_top, net, fy, fill=tone("#9aa0ad", P), width=max(2, 1.6 * u))
        c.create_rectangle(net - 2.2 * u, net_top + 1.6 * u, net + 2.2 * u, net_top + 11 * u,
                           fill=tone("#10131c", P), outline="")
        for k in range(1, 5):
            yy = net_top + 1.6 * u + k * 2.0 * u
            c.create_line(net - 2.2 * u, yy, net + 2.2 * u, yy, fill=tone("#cfd4de", P, 0.5))
        c.create_rectangle(net - 2.6 * u, net_top, net + 2.6 * u, net_top + 1.7 * u, fill=tone("#f6f6f6", P), outline="")

    def _hqm_otext(self, c, x, y, text, px, fill, edge, anchor="center", angle=0):
        font = self._f(px, True)
        for dx, dy in ((-1.2, 0), (1.2, 0), (0, -1.2), (0, 1.2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            c.create_text(x + dx, y + dy, text=text, fill=edge, font=font, anchor=anchor, angle=angle)
        c.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor, angle=angle)

    def _draw_hqmatch(self, c, w, h, S, P):
        t, now, run = S["t"], S["now"], P["running"]
        tone = self._vy_tone
        M, scr = self._hq_data()
        teams = (HQ_TEAMS[M["a"]], HQ_TEAMS[M["b"]])
        jers = self._hq_colors(M)
        G = self._hqm_geo(w, h)
        u, fy, net, y0, y1, br = G["u"], G["fy"], G["net"], G["y0"], G["y1"], G["br"]
        pct = max(0.0, min(1.0, S["pct"]))
        tgt = scr["total"] if S["met"] else _bisect_right(scr["thr"], pct + 1e-9)
        key = (M["seed"], M["winner"], w, h)
        st = self._anim_state.get("hqm")
        if st is None or st["key"] != key:
            st = self._anim_state["hqm"] = self._hqm_init(key, M, scr, tgt, t)
        self._hqm_step(st, G, M, scr, tgt, t)
        cs, final = st["cs"], st["final"]
        state = scr["states"][min(st["shown"], scr["total"])]

        self._hqm_arena(c, G, P)

        # ── players ──
        win_side = M["winner"] if final else st["win_side"]
        celebrate = win_side is not None and (final or t > st.get("T_land", 0) + 0.3)
        order = [(s, r) for s in (1, 0) for r in ("R", "T", "A")]
        for side, role in order:
            team, d = teams[side], self._hqm_dir(side)
            roster = team["A"][st["att"][side]] if role == "A" else team[role]
            name, num, hair = roster
            home = self._hqm_home(G, side, role)
            ph = side * 1.7 + {"R": 0.0, "T": 1.1, "A": 2.3}[role]
            if final and not cs:
                best = None
            else:
                best = None
                bd = 9.0
                for ct in cs:
                    if ct["side"] == side and ct["role"] == role and ct["T"] - 1.3 <= t <= ct["T"] + 1.4:
                        if abs(t - ct["T"]) < bd:
                            best, bd = ct, abs(t - ct["T"])
            bx = home
            if best is not None:
                T = best["T"]
                bx = home + (best["xb"] - home) * _smooth((t - (T - 1.25)) / 0.95) * (1 - _smooth((t - (T + 0.3)) / 1.0))
            kw = self._hqm_idle(role, t, ph)
            dx = 0.0
            if celebrate:
                if side == win_side:
                    ex = 2.5 * (0.5 + 0.5 * math.sin(now * 9 + ph))
                    kw = dict(crouch=0.0, lean=0.0, jump=max(0.0, 2.5 * math.sin(now * 6 + ph)),
                              front=(5.0, -30.0 - ex), back=(-1.5, -30.0))
                else:
                    kw = dict(crouch=0.35, lean=0.5, front=(1.0, -8.0), back=(0.0, -8.5))
            elif best is not None:
                lead, tail = best["lead"], best["tail"]
                p = (t - (best["T"] - lead)) / (lead + tail)
                if 0.0 <= p <= 1.0:
                    act, dx = self._hqm_pose(best["kind"], p, t, ph)
                    if best["kind"] == "spike":
                        wgt = _smooth(p / 0.10) * (1 - _smooth((p - 0.88) / 0.12))
                    else:
                        wgt = _smooth(p / 0.30) * (1 - _smooth((p - 0.70) / 0.30))
                    kw = _hq_mix(kw, act, wgt)
                    dx *= wgt
            self._hq_figure(c, bx + d * dx * u, fy, u, P, jers[side], str(num), hair, face=d, **kw)

        # ── ball ──
        bp = self._hqm_ball_pos(st, G, t)
        if bp is not None:
            bxx, byy = bp
            byy = max(byy, y0 + br + 1)
            if byy < fy - 4 * u:
                c.create_oval(bxx - br * 0.9, fy + 1.2 * u - 1, bxx + br * 0.9, fy + 1.2 * u + 1,
                              fill=lerp_color(tone("#7a4a22", P, 0.5), "#000000", 0.3), outline="")
            self._hq_ball(c, bxx, byy, br, t * 140, P)
        c.create_rectangle(0, y0, w - 1, y1, outline=lerp_color(P["bg"], P["fg"], 0.30))

        # ── court captions ──
        spx = self._fit("SPRING HIGH NATIONALS · SEMI-FINAL", w * 0.66, max(6, G["strip"] * 0.34), bold=False)
        self._vy_outlined(c, 4, y0 + spx * 0.8, f"{M['tour']} · {M['round']}".upper(), spx,
                          lerp_color(P["bg"], "#ffffff", 0.7) if run else P["muted"], P, anchor="w", bold=False)
        hits = sum(1 for ct in cs if ct["T"] <= t)
        if hits >= 5 and not st["scored"] and not final:
            self._vy_outlined(c, w - 5, y0 + spx * 0.8, f"RALLY {hits}", spx, "#ffd23f" if run else P["muted"], P,
                              anchor="e", bold=False)
        if st["banner"] and t - st["banner"][0] < 2.6 and not final:
            self._vy_outlined(c, w / 2, (y0 + y1) / 2 - 4, st["banner"][1], max(9, int((y1 - y0) * 0.22)),
                              "#ffd23f" if run else P["muted"], P)
        if final:
            tm = teams[M["winner"]]
            fl = "#ffd700" if int(now * 3) % 2 == 0 else "#fff3b0"
            self._vy_outlined(c, w / 2, (y0 + y1) / 2 - 2, f"{tm['name'].upper()} WINS!", self._fit(f"{tm['name'].upper()} WINS!",
                              w * 0.84, (y1 - y0) * 0.28), fl if run else P["muted"], P)
            rng = random.Random(int(now * 4))
            for _ in range(6):
                c.create_polygon(star4(rng.uniform(w * 0.05, w * 0.95), rng.uniform(y0 + 3, fy - 6 * u), rng.uniform(1.6, 3.2)),
                                 fill="#fff3b0", outline="")

        # ── cinematic moments ──
        cine = st["cine"]
        if cine is None and not final and run and t >= st["cine_next"]:
            rng = st["rng"]
            kind = rng.choice(("receive", "set", "spike"))
            side = rng.randrange(2)
            tm = teams[side]
            role = {"receive": "R", "set": "T", "spike": "A"}[kind]
            who = rng.choice(tm["A"]) if role == "A" else tm[role]
            cine = st["cine"] = {"kind": kind, "side": side, "t0": t, "dur": 3.8, "who": who, "team": tm,
                                 "jersey": jers[side]}
        if cine is not None:
            if t - cine["t0"] > cine["dur"]:
                st["cine"] = None
                st["cine_next"] = t + st["rng"].uniform(28, 65)
            else:
                self._hqm_cine(c, G, P, cine, t)

        self._hqm_strip(c, G, S, P, M, teams, jers, state, st, final)

    def _hqm_strip(self, c, G, S, P, M, teams, jers, state, st, final):
        w, strip, run = G["w"], G["strip"], P["running"]
        now = S["now"]
        px = self._fit(S["text"], w * 0.36, strip * 0.80)
        self._text(c, 4, strip / 2, S["text"], px, P["fg"], P, anchor="w")
        x_start = 4 + self._font_obj(px).measure(S["text"]) + 8
        region = w - 4 - x_start
        sa, sb, pa, pb, setno, done = state
        npx = strip * 0.74
        cpx = strip * 0.50
        for _ in range(8):                                                  # shrink until the scoreboard fits
            fn, fc = self._font_obj(npx), self._font_obj(cpx)
            wp = fn.measure("00")
            wc = max(fc.measure(tm["short"]) for tm in teams) + 6
            total = 2 * (wc + wp) + 22
            if total <= region or npx <= 7:
                break
            npx, cpx = npx * 0.9, cpx * 0.9
        cx = x_start + region / 2
        cy = strip / 2 - 1
        ink = "#ffffff" if run else P["muted"]
        for side in (0, 1):
            sgn = -1 if side == 0 else 1
            xcode_in = cx + sgn * (4 + wp + 5)                              # inner edge of the code chip
            x0c, x1c = (xcode_in - wc, xcode_in) if side == 0 else (xcode_in, xcode_in + wc)
            c.create_rectangle(x0c, cy - cpx * 0.78, x1c, cy + cpx * 0.78, fill=self._vy_tone(jers[side], P), outline="")
            lum = sum(_hex_rgb(jers[side]))
            c.create_text((x0c + x1c) / 2, cy, text=teams[side]["short"], fill="#10131c" if lum > 420 else "#ffffff",
                          font=self._f(cpx))
            sets = (sa, sb)[side]
            for k in range(2):                                              # sets won
                c.create_oval(x0c + 3 + k * 5, strip - 4.5, x0c + 6 + k * 5, strip - 1.5,
                              fill=("#ffd23f" if k < sets else lerp_color(P["bg"], P["muted"], 0.5)) if run else P["muted"], outline="")
            pts = (pa, pb)[side]
            c.create_text(cx + sgn * 4, cy, text=str(pts), fill=ink, font=self._f(npx), anchor="e" if side == 0 else "w")
        c.create_text(cx, cy - 1, text=":", fill=P["fg2"] if run else P["muted"], font=self._f(npx))
        if not final:                                                        # who serves
            ss = st["server"]
            xx = cx + (-1 if ss == 0 else 1) * (4 + wp / 2)
            c.create_oval(xx - 2.2, strip - 4.4, xx + 2.2, strip - 0.2, fill="#ffd23f" if run else P["muted"], outline="")

    def _hqm_cine(self, c, G, P, cine, t):
        """Cut-in: a manga-style close-up of one receive / set / spike."""
        tone = self._vy_tone
        w, y0, y1 = G["w"], G["y0"], G["y1"]
        ch = y1 - y0
        p = (t - cine["t0"]) / cine["dur"]
        kind, side = cine["kind"], cine["side"]
        face = 1 if side == 0 else -1
        acc = cine["jersey"] if sum(_hex_rgb(cine["jersey"])) > 250 else cine["team"]["trim"]
        n0 = max(c.find_all() or (0,))
        base = lerp_color("#080a16", acc, 0.20)
        c.create_rectangle(0, y0, w, y1, fill=tone(base, P, 0.5), outline="")
        # focus lines
        fcx, fcy = w * (0.5 - face * 0.02), y0 + ch * 0.50
        rng = random.Random(int(t * 14))
        for i in range(30):
            ang = i / 30 * math.tau + rng.uniform(-0.06, 0.06)
            ca, sa_ = math.cos(ang), math.sin(ang)
            r1 = ch * rng.uniform(0.28, 0.5)
            r2 = min(w * rng.uniform(0.7, 1.2), _hq_ray(fcx, fcy, ca, sa_, 0, y0, w, y1))
            if r2 > r1:
                c.create_line(fcx + ca * r1, fcy + sa_ * r1, fcx + ca * r2, fcy + sa_ * r2,
                              fill=lerp_color(tone(base, P, 0.5), tone(acc, P), rng.uniform(0.25, 0.8)),
                              width=rng.choice((1, 1, 2)))
        # timeline: approach -> hit-stop at the contact -> follow-through
        q = max(0.0, min(1.0, (p - 0.06) / 0.84))
        pc = 0.5
        if q < 0.45:
            pp = pc * q / 0.45
        elif q < 0.55:
            pp = pc
        else:
            pp = pc + (1 - pc) * (q - 0.55) / 0.45
        ext = {"receive": 27.0, "set": 40.0, "spike": 46.0}[kind]
        cap = {"receive": 3.3, "set": 2.7, "spike": 2.3}[kind]
        feet_y = y1 + 12
        U = min(cap, (feet_y - y0 - 3) / ext)
        xf = w * (0.5 + face * 0.08)
        act, dx = self._hqm_pose(kind, pp, t, 0.0)
        xfeet = xf + face * dx * U
        name, num, hair = cine["who"]
        self._hq_figure(c, xfeet, feet_y, U, P, cine["jersey"], str(num), hair, face=face, **act)
        # the ball: in -> contact -> out
        jmp = act.get("jump", 0.0)
        off = {"receive": (7.4, -17.5), "set": (2.8, -40.0), "spike": (7.0, -43.9)}[kind]
        cxp = xfeet + face * off[0] * U
        cyp = feet_y + off[1] * U + (0 if kind == "spike" else -jmp * U)
        if kind == "spike":
            cyp = feet_y + (-43.9) * U
        if kind == "receive":
            s0, e0 = (cxp + face * w * 0.55, y0 - 6), (cxp + face * w * 0.42, y0 + 6)
        elif kind == "set":
            s0, e0 = (cxp - face * w * 0.45, cyp + ch * 0.5), (cxp + face * w * 0.55, cyp - 4)
        else:
            s0, e0 = (cxp + face * w * 0.38, cyp + 14), (cxp + face * w * 0.62, y1 + 8)
        brc = max(4.0, 3.9 * U)

        def path(qq):
            if qq <= 0.45:                                                   # incoming
                s = qq / 0.45
                x = s0[0] + (cxp - s0[0]) * s
                y = s0[1] + (cyp - s0[1]) * s
                if kind in ("set", "spike"):
                    y -= (ch * 0.35 if kind == "set" else ch * 0.18) * 4 * s * (1 - s)
                return x, y
            if qq <= 0.55:
                return cxp, cyp
            s = (qq - 0.55) / 0.45
            x = cxp + (e0[0] - cxp) * s
            y = cyp + (e0[1] - cyp) * s
            if kind == "receive":
                y -= ch * 0.55 * 4 * s * (1 - s)
            elif kind == "set":
                y -= ch * 0.25 * 4 * s * (1 - s)
            return x, y
        bxp, byp = path(q)
        if q > 0.55 or q < 0.40:                                             # motion streak
            pts = [path(max(0.0, min(1.0, q - k * 0.025))) for k in range(6, -1, -1)]
            flat = [v for pt in pts for v in (max(1.0, min(w - 1.0, pt[0])), max(y0 + 1.0, min(y1, pt[1])))]
            c.create_line(*flat, fill=tone("#ffffff", P, 0.4), width=max(1.5, brc * 0.5), capstyle="round")
        byp = max(byp, y0 + brc + 1)
        self._hq_ball(c, bxp, byp, brc, t * 200, P)
        # impact
        if 0.45 <= q <= 0.75:
            k = (q - 0.45) / 0.30
            c.create_polygon(star4(cxp, cyp, ch * (0.55 - 0.35 * k) * (1.0 if kind == "spike" else 0.7)),
                             fill=lerp_color("#ffffff", tone(acc, P), k), outline="")
            c.create_oval(cxp - ch * 0.6 * k, cyp - ch * 0.6 * k, cxp + ch * 0.6 * k, cyp + ch * 0.6 * k,
                          outline=lerp_color("#ffffff", tone(acc, P), k), width=2)
            sfx = {"receive": "BUMP!", "set": "TOSS!", "spike": "BAAM!"}[kind]
            self._hqm_otext(c, cxp + face * w * 0.12, cyp - ch * 0.22, sfx, max(8, int(ch * 0.22)), "#ffffff",
                            tone(acc, P), angle=-8 * face)
        # banner
        if 0.10 < p < 0.92:
            word = {"receive": "RECEIVE!", "set": "SET!", "spike": "SPIKE!"}[kind]
            slide = (1 - _smooth((p - 0.10) / 0.10)) * w * 0.4
            bxx = (6 - slide) if face > 0 else (w - 6 + slide)
            anch = "sw" if face > 0 else "se"
            wpx = self._fit(word, w * 0.5, ch * 0.34)
            self._hqm_otext(c, bxx, y1 - ch * 0.14, word, wpx, "#fde047" if P["running"] else P["muted"], "#0b0b12", anchor=anch)
            sub = f"{name or {'receive': 'Libero', 'set': 'Setter', 'spike': 'Ace'}[kind]} · {cine['team']['name']}"
            self._hqm_otext(c, bxx, y1 - 3, sub, self._fit(sub, w * 0.55, ch * 0.15, bold=False), "#ffffff", "#0b0b12",
                            anchor=anch)
        # flash in / fade out + a little shake right after the contact
        if p < 0.08:
            c.create_rectangle(0, y0, w, y1, fill="#ffffff", stipple="gray50" if p < 0.04 else "gray25", outline="")
        elif p > 0.93:
            c.create_rectangle(0, y0, w, y1, fill="#000000", stipple="gray50", outline="")
        c.create_rectangle(0, y0, w - 1, y1, outline=tone(acc, P), width=2)
        if 0.45 <= q <= 0.62:
            amp = 3.0 * (1 - (q - 0.45) / 0.17)
            sx, sy = rng.uniform(-amp, amp), rng.uniform(-amp, amp)
            for iid in c.find_all():
                if iid > n0:
                    c.move(iid, sx, sy)
