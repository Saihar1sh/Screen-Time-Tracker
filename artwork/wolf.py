"""Wolf (Sekiro) in his sword guard, blade held level and pointing right.

Follows a front-on drawing of him (640 x 991).  The motion blur of a second blade in the reference is left out.
POSE picks the drawing; only "guard" so far.
"""
import ink
from ink import LINE, Drawing

SCARF, SCARFS, SCARFH = (196, 96, 58), (140, 60, 40), (228, 140, 92)
KIM, KIMS, KIMH = (170, 78, 54), (118, 48, 36), (204, 112, 80)
PANT, PANTS, PANTH = (118, 90, 72), (80, 58, 46), (152, 122, 96)
WRAP, WRAPS = (214, 196, 170), (158, 138, 116)
ARM, ARMS, ARMH = (62, 54, 50), (34, 28, 26), (112, 100, 90)
SK, SKS = (234, 194, 158), (186, 134, 100)
HAIR, HAIRH = (38, 30, 28), (92, 72, 62)
BLADE, BLADES = (226, 232, 240), (150, 160, 178)
HILT, GOLD = (40, 30, 34), (196, 158, 70)
SHEATH, RED = (72, 42, 32), (168, 48, 40)
SANDAL = (122, 62, 42)
POSE = "guard"
globals().update(ink.OVERRIDES)

LW = 2.4


def heavier(k):
    line = k._line
    k._line = lambda pts, width, colour, taper=False: line(pts, width * LW, colour, taper)


def guard():
    k = Drawing(640, 991)
    heavier(k)

    # ── behind him: the sword on his back, then the legs (traced from a 1.5x view at (0, 0)) ──
    k.frame(30, 40, 1.28)
    k.shape(k.tube([(152, 48, 9), (250, 232, 8)]), SHEATH, [(RED, k.tube([(170, 80, 9.5), (182, 104, 9.5)]))], width=1.0)

    k.frame(40, 330, 0.936)                         # the legs, from a 1.9x view whose corner is (40, 330)
    k.shape("M 300 140 Q 345 190 366 250 Q 364 300 346 340 L 308 346 Q 288 300 262 250 Q 240 210 236 150 Z", PANT,
            [(PANTS, "M 330 180 Q 360 240 362 300 Q 352 330 340 340 Q 350 260 330 180 Z"), (PANTH, "M 250 160 Q 290 160 318 180 Q 280 178 256 182 Z")], width=1.0)
    k.shape("M 305 338 L 352 328 Q 392 400 408 520 L 380 526 Q 356 450 322 400 Z", WRAP, [(WRAPS, "M 340 332 L 352 328 Q 392 400 408 520 L 394 522 Q 376 420 340 332 Z")], width=1.0)
    for y in (360, 390, 420, 450, 480, 505):
        k.stroke(f"M {312 + (y - 340) * 0.25} {y} L {360 + (y - 340) * 0.3} {y - 10}", 0.6, taper=False)
    k.stroke("M 320 372 L 380 352", 1.4, RED, taper=False)
    k.shape("M 370 520 L 412 515 Q 428 560 426 586 Q 410 594 388 590 Q 370 562 370 520 Z", SANDAL, [(WRAPS, "M 376 540 L 418 534 L 420 546 L 378 552 Z")], width=1.0)

    k.shape("M 182 150 Q 120 168 62 198 Q 30 232 36 270 Q 72 288 112 280 Q 152 266 196 250 Q 242 240 246 200 Q 240 160 182 150 Z", PANT,
            [(PANTS, "M 36 250 Q 40 270 72 284 Q 112 280 152 266 Q 196 250 220 244 Q 160 250 110 262 Q 70 266 36 250 Z"),
             (PANTH, "M 80 196 Q 130 172 190 160 Q 140 184 96 208 Z")], width=1.0)
    for s_ in ("M 80 220 Q 120 230 160 220", "M 120 190 Q 150 200 190 196", "M 60 250 Q 100 256 140 248"):
        k.stroke(s_, 0.6)
    k.shape("M 80 276 L 130 262 Q 156 320 182 384 L 142 396 Q 108 334 80 276 Z", WRAP, [(WRAPS, "M 116 266 L 130 262 Q 156 320 182 384 L 168 388 Q 144 320 116 266 Z")], width=1.0)
    for y in (295, 320, 345, 370):
        k.stroke(f"M {88 + (y - 280) * 0.45} {y} L {134 + (y - 280) * 0.5} {y - 12}", 0.6, taper=False)
    k.shape("M 104 388 L 188 398 Q 194 410 184 418 Q 140 438 66 452 Q 60 444 72 436 Q 90 410 104 388 Z", SANDAL,
            [(WRAPS, "M 110 396 L 180 404 L 178 412 L 106 404 Z")], width=1.0)
    k.shape("M 178 230 L 246 226 L 240 330 L 228 300 L 218 332 L 206 296 L 192 324 L 186 290 Z", (104, 78, 62), width=0.9)
    k.shape("M 182 105 Q 250 98 304 102 Q 320 150 300 168 Q 240 176 176 166 Z", (140, 104, 82), [(PANTS, "M 176 150 Q 240 160 310 150 L 300 168 Q 240 176 176 166 Z")], width=0.9)
    k.shape("M 312 60 Q 346 92 380 200 Q 410 300 426 386 L 404 372 L 394 380 Q 370 320 356 250 Q 334 170 300 110 Z", SCARF,
            [(SCARFS, "M 300 110 Q 334 170 356 250 Q 370 320 394 380 L 404 372 Q 380 260 340 150 Z")], width=1.0)

    # ── upper body, from a 2.6x view whose corner is (30, 40) ─────────────────
    k.frame(30, 40, 1.28)
    k.shape("M 175 300 Q 220 250 300 255 Q 370 250 430 320 Q 466 420 470 520 Q 420 560 300 565 Q 230 560 200 470 Q 180 380 175 300 Z", KIM,
            [(KIMS, "M 430 320 Q 466 420 470 520 Q 440 545 400 552 Q 450 450 430 320 Z"),
             (KIMH, "M 210 290 Q 250 270 280 272 Q 240 290 220 310 Z")], width=1.0)
    for d in ("M 250 330 Q 270 400 262 480", "M 300 340 Q 330 420 320 500", "M 380 340 Q 410 420 400 500", "M 430 360 Q 450 430 445 500",
              "M 220 380 Q 240 430 236 470"):
        k.stroke(d, 0.8)
    k.shape("M 300 300 L 360 300 Q 340 340 320 380 Q 310 340 300 300 Z", KIMS, width=0.8)
    k.stroke("M 330 410 Q 400 398 462 395", 1.4, RED, taper=False)
    k.shape("M 300 490 Q 390 480 480 480 L 482 505 Q 390 508 300 520 Z", WRAP, [(WRAPS, "M 300 510 Q 390 500 482 497 L 482 505 Q 390 508 300 520 Z")], width=0.9)
    k.shape(k.tube([(392, 462, 10), (585, 642, 9)]), SHEATH, [(RED, k.tube([(410, 478, 11), (420, 488, 11)]))], width=1.0)
    k.shape("M 215 215 Q 250 245 285 255 Q 330 235 360 210 Q 395 240 420 300 Q 380 330 330 315 Q 285 330 240 320 Q 200 290 205 250 Z", SCARF,
            [(SCARFS, "M 240 320 Q 285 330 330 315 Q 380 330 420 300 Q 400 280 380 285 Q 330 300 285 300 Q 250 300 230 290 Z"),
             (SCARFH, "M 222 230 Q 250 252 282 262 Q 250 262 226 250 Z")], width=1.0)
    for d in ("M 230 270 Q 270 290 300 286", "M 340 260 Q 370 280 400 290", "M 250 300 Q 300 310 350 300"):
        k.stroke(d, 0.7)

    # the bandaged arm, the iron prosthetic crossing in front, hands on the hilt
    k.shape("M 210 260 Q 170 262 150 290 Q 140 330 165 352 Q 200 350 222 330 Z", KIM,
            [(KIMS, "M 150 300 Q 146 336 165 352 Q 200 350 222 330 Q 190 338 160 322 Z")], width=1.0)
    k.shape("M 175 290 Q 140 280 95 290 Q 68 278 55 300 Q 88 330 130 345 Q 170 345 200 330 Z", WRAP,
            [(WRAPS, "M 55 300 Q 88 330 130 345 Q 170 345 200 330 Q 150 330 110 318 Z")], width=1.0)
    for x in (90, 115, 140, 165):
        k.stroke(f"M {x} 288 L {x - 6} 338", 0.6, taper=False)
    k.shape("M 205 330 Q 290 305 350 305 Q 385 330 380 370 Q 340 395 270 410 Q 210 420 185 390 Z", ARM,
            [(ARMS, "M 185 390 Q 210 420 270 410 Q 340 395 380 370 Q 330 380 270 392 Q 220 400 190 380 Z"),
             (ARMH, "M 220 330 Q 290 312 340 312 Q 290 326 226 342 Z")], width=1.1)
    for x in (245, 272, 299, 326):
        k.stroke(f"M {x} 312 L {x + 6} 402", 1.2, WRAPS, taper=False)
    for x in (258, 286, 313):
        k.oval(x, 340, 4, 4, ARMH, LINE, 0.5)
    k.shape("M 352 312 Q 384 314 398 334 Q 400 362 384 376 Q 362 380 352 366 Z", ARM,
            [(ARMS, "M 352 352 Q 370 372 384 376 Q 398 362 400 346 Q 380 360 356 346 Z")], width=1.0)
    for y in (328, 344, 360):
        k.stroke(f"M 360 {y} L 394 {y + 2}", 0.6, ARMH, taper=False)
    k.shape(k.tube([(25, 256, 9), (205, 234, 10)]), HILT, width=1.0)
    for x in (50, 80, 110, 140, 170):
        k.stroke(f"M {x} {253 - (x - 25) * 0.12} L {x + 12} {247 - (x - 25) * 0.12}", 0.6, GOLD, taper=False)
    k.shape("M 45 250 Q 70 232 100 236 Q 114 258 108 290 Q 80 302 55 288 Z", WRAP, [(SK, "M 70 240 Q 92 240 104 256 Q 84 252 70 250 Z")], width=1.0)
    k.shape("M 150 205 Q 185 198 212 210 Q 217 240 195 252 Q 160 250 148 232 Z", SK,
            [(SKS, "M 148 232 Q 160 250 195 252 Q 210 246 214 236 Q 180 242 150 226 Z")], width=1.0)
    for s in ("M 168 208 Q 170 222 166 236", "M 184 205 Q 188 220 184 238"):
        k.stroke(s, 0.6)
    k.shape("M 220 221 Q 400 212 586 206 L 586 216 Q 400 230 220 241 Z", BLADE, [(BLADES, "M 220 233 Q 400 223 586 213 L 586 216 Q 400 230 220 241 Z")], width=0.9)
    k.oval(212, 229, 9, 22, GOLD, LINE, 0.9)

    # head: topknot, face, the scarf at his chin
    k.shape("M 262 82 L 246 28 L 270 50 L 280 14 L 292 48 L 314 20 L 308 60 L 328 44 L 318 82 Z", HAIR, [(HAIRH, "M 270 50 L 280 14 L 284 56 Z")], width=1.0)
    k.shape("M 218 150 Q 216 100 250 78 Q 300 70 340 95 Q 352 120 348 150 L 335 140 L 232 140 Z", HAIR, [(HAIRH, "M 250 84 Q 290 76 320 88 Q 290 86 256 96 Z")], width=1.0)
    k.shape("M 233 130 Q 285 124 335 132 Q 341 160 338 180 Q 334 214 312 240 Q 290 254 285 253 Q 262 246 242 216 Q 230 180 233 130 Z", SK,
            [(SKS, "M 312 140 Q 338 160 336 190 Q 330 220 312 240 Q 290 254 285 253 Q 320 200 312 140 Z")], width=1.0)
    k.shape("M 230 160 Q 222 166 226 184 Q 232 190 236 186 Z", SK, width=0.8)
    k.shape("M 338 162 Q 346 166 344 184 Q 338 190 334 186 Z", SKS, width=0.8)
    for d in ("M 236 132 Q 250 118 262 140 Q 256 130 240 140 Z", "M 268 128 Q 284 118 298 140 Q 286 130 272 142 Z", "M 300 130 Q 318 120 332 140 Q 318 132 304 142 Z"):
        k.shape(d, HAIR, width=0.6)
    k.shape("M 240 160 L 276 166 L 274 174 L 242 168 Z", LINE, width=0.3)
    k.shape("M 290 168 L 330 156 L 332 164 L 292 176 Z", LINE, width=0.3)
    k.shape("M 248 176 Q 262 172 274 180 Q 262 186 250 182 Z", (240, 236, 226), width=0.6)
    k.oval(263, 179, 3.2, 3.2, LINE)
    k.shape("M 292 182 Q 306 174 320 176 Q 312 186 296 186 Z", (240, 236, 226), width=0.6)
    k.oval(306, 180, 3.2, 3.2, LINE)
    k.stroke("M 282 186 L 278 212 L 290 214", 0.8)
    k.stroke("M 270 230 Q 284 226 300 230", 1.0)
    k.stroke("M 252 196 L 262 214", 0.6, SKS)
    k.stroke("M 296 150 L 268 188", 0.5, (150, 90, 80))          # the old scar across his brow
    k.shape("M 250 238 Q 285 262 330 236 Q 334 252 322 268 Q 285 280 252 262 Z", SCARF, [(SCARFS, "M 252 254 Q 285 272 326 256 L 322 268 Q 285 280 252 262 Z")], width=1.0)
    k.save("wolf_guard")


guard()
