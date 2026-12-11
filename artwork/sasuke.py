"""Sasuke (Shippuden) diving in to the left, the Chidori raised behind his head, teeth gritted.

Follows a clean anime-style render (1024 x 739), by the same artist as the Naruto one.  He dives to the left, at
his rival.  The Chidori is not in the picture: the scene draws it at his raised hand, at CHIDORI.
"""
import ink
from ink import LINE, WHITE, Drawing

GR, GRS, GRH = (168, 166, 178), (120, 118, 134), (206, 204, 214)
NV, NVS, NVH = (64, 62, 108), (38, 36, 70), (96, 94, 146)
ROPE, ROPES, ROPEH = (150, 110, 180), (104, 72, 134), (190, 156, 214)
BK, BKH = (34, 34, 44), (80, 82, 100)
HR, HRH = (22, 34, 46), (54, 96, 110)
SK, SKS, SKH = (250, 218, 196), (222, 168, 140), (255, 236, 222)
EYE = (190, 24, 34)
globals().update(ink.OVERRIDES)

LW = 2.4
CHIDORI = (633, 104)            # where his raised hand is, in the reference's own coordinates


def heavier(k):
    line = k._line
    k._line = lambda pts, width, colour, taper=False: line(pts, width * LW, colour, taper)


def dive():
    k = Drawing(1024, 739)
    heavier(k)
    legs, upper = (500, 40, 1.0835), (440, 30, 1.970)             # a 2.2x view of his legs, a 4x view of his head and arms

    # ── legs: the back one stretched out behind, the front knee tucked under ──
    k.frame(*legs)
    k.shape("M 290 300 Q 360 300 400 330 Q 440 370 460 410 L 430 430 Q 400 400 360 380 Q 320 370 290 360 Z", NV,
            [(NVS, "M 290 340 Q 330 360 370 372 Q 410 392 430 430 L 446 420 Q 420 380 380 350 Q 330 330 290 320 Z")], width=1.0)
    k.shape("M 420 396 Q 446 386 466 410 Q 488 440 498 462 L 476 476 Q 452 448 430 430 Z", BK, [(BKH, "M 430 400 Q 450 396 466 414 Q 450 410 436 412 Z")], width=1.0)
    k.shape("M 476 456 Q 500 450 516 468 Q 534 492 540 522 Q 530 530 516 522 Q 496 500 478 482 Z", SK,
            [(SKS, "M 478 482 Q 496 500 516 522 Q 530 530 540 522 Q 520 514 500 494 Z")], width=0.9)
    k.stroke("M 486 470 L 532 518", 1.1, BK, taper=False)
    k.shape("M 150 180 Q 220 176 262 208 Q 330 256 392 300 Q 420 332 410 410 L 330 400 Q 300 382 272 372 Q 252 420 252 462 "
            "Q 222 484 190 472 Q 168 424 176 380 Q 160 340 150 280 Z", NV,
            [(NVS, "M 176 380 Q 168 424 190 472 Q 222 484 252 462 Q 220 468 200 452 Q 186 420 190 380 Z"),
             (NVS, "M 330 300 Q 400 330 410 410 L 380 406 Q 390 350 330 300 Z"), (NVH, "M 170 196 Q 220 190 256 214 Q 220 204 176 212 Z")], width=1.0)
    for d in ("M 200 260 Q 260 300 330 330", "M 190 330 Q 230 360 270 372", "M 210 400 Q 230 430 232 460"):
        k.stroke(d, 0.7, NVS)
    k.shape("M 130 190 Q 200 170 270 214 Q 290 250 270 290 Q 220 320 160 300 Q 120 250 130 190 Z", ROPE,
            [(ROPES, "M 160 300 Q 220 320 270 290 Q 280 270 282 250 Q 230 290 170 280 Z"), (ROPEH, "M 150 196 Q 200 184 250 210 Q 200 200 156 210 Z")], width=1.0)
    for i in range(6):                                              # the twists of the rope
        x = 150 + i * 22
        k.stroke(f"M {x} {210 + i * 6} Q {x + 12} {230 + i * 6} {x + 4} {256 + i * 6}", 0.7, ROPES)
    k.shape("M 160 280 Q 180 300 170 360 Q 150 380 136 360 Q 140 320 160 280 Z", ROPE, [(ROPES, "M 150 330 Q 160 360 170 360 Q 150 380 136 360 Z")], width=0.9)

    # ── shirt, the arm raised behind for the Chidori, head, the arm reaching forward ──
    k.frame(*upper)
    k.shape("M 300 252 Q 320 192 360 172 Q 402 168 424 200 Q 404 262 382 322 L 330 332 Z", GR,
            [(GRS, "M 382 322 Q 404 262 424 200 Q 430 220 420 260 Q 404 300 392 324 Z"), (GRH, "M 320 210 Q 350 182 390 178 Q 350 196 326 226 Z")], width=0.55)
    k.shape("M 352 192 Q 372 152 402 140 Q 432 150 438 172 Q 420 202 400 212 Z", SK, [(SKS, "M 400 212 Q 420 202 438 172 Q 426 196 404 200 Z")], width=0.5)
    k.shape("M 396 128 Q 420 112 444 124 Q 450 150 436 162 Q 412 166 398 150 Z", SK, [(SKH, "M 404 124 Q 420 116 436 122 Q 420 124 408 134 Z")], width=0.5)
    k.shape("M 190 382 Q 240 300 320 262 Q 420 262 472 330 L 472 522 Q 380 522 330 512 Q 260 500 190 422 Z", GR,
            [(GRS, "M 190 400 Q 260 480 330 500 Q 400 512 472 510 L 472 522 Q 380 522 330 512 Q 260 500 190 422 Z"),
             (GRS, "M 420 300 Q 472 330 472 420 Q 450 360 410 320 Z"), (GRH, "M 260 310 Q 300 280 350 274 Q 300 296 270 330 Z")], width=0.55)
    k.stroke("M 232 300 Q 340 420 462 500", 0.5, (236, 236, 240), taper=False)                 # the zip
    for d in ("M 300 340 Q 340 380 380 420", "M 360 300 Q 400 350 430 400", "M 250 420 Q 300 460 360 480"):
        k.stroke(d, 0.4, GRS)
    k.shape("M 180 300 Q 240 290 292 302 L 302 420 Q 240 420 190 400 Z", GR, [(GRS, "M 190 400 Q 240 420 302 420 L 300 398 Q 240 402 194 384 Z")], width=0.55)

    # the arm reaching forward and down, fingers spread
    k.shape("M 300 488 Q 340 480 364 500 Q 360 540 334 562 Q 306 560 296 530 Z", GR, [(GRS, "M 296 530 Q 306 560 334 562 Q 350 550 358 530 Q 330 546 300 520 Z")], width=0.5)
    k.shape("M 300 540 Q 330 548 336 570 L 282 656 Q 262 650 252 636 Z", SK, [(SKS, "M 336 570 L 282 656 Q 274 652 268 648 L 322 556 Z")], width=0.5)
    k.shape("M 262 576 Q 300 584 338 612 L 310 664 Q 274 652 248 630 Z", BK, [(BKH, "M 270 584 Q 300 592 330 614 Q 300 604 272 596 Z")], width=0.5)
    k.shape("M 236 640 Q 262 630 284 652 Q 280 680 262 700 Q 236 704 222 688 Q 220 660 236 640 Z", SK,
            [(SKS, "M 222 688 Q 236 704 262 700 Q 276 688 280 674 Q 254 690 230 676 Z")], width=0.5)
    for spine in ([(232, 668, 5), (210, 686, 4.5), (200, 706, 4)], [(244, 680, 5), (226, 702, 4.5), (220, 720, 4)],
                  [(258, 686, 5), (246, 708, 4.5), (244, 724, 4)], [(270, 686, 4.5), (264, 706, 4), (266, 718, 3.5)]):
        k.finger(spine, SK, SKS, SKH, width=0.45)

    # head: face turned down to the left, hair swept back
    k.shape("M 186 256 Q 206 246 216 268 Q 218 292 204 300 Q 188 300 184 284 Z", SK, [(SKS, "M 190 266 Q 206 270 206 296 Q 192 298 188 284 Z")], width=0.5)
    k.shape("M 100 300 Q 122 268 180 270 Q 212 282 222 322 Q 224 360 202 380 Q 172 392 142 372 Q 110 352 100 320 Z", SK,
            [(SKS, "M 180 276 Q 214 290 220 330 Q 220 362 202 380 Q 210 330 180 276 Z"), (SKH, "M 110 300 Q 124 284 150 282 Q 128 294 118 312 Z")], width=0.55)
    k.shape("M 116 302 Q 132 296 150 306 Q 144 322 126 322 Z", WHITE, width=0.4)
    k.oval(136, 312, 6, 7, EYE)
    k.oval(136, 312, 2.4, 2.8, LINE)
    k.shape("M 112 290 L 156 298 L 154 306 L 114 298 Z", LINE, width=0.15)
    k.shape("M 138 350 Q 160 342 182 350 L 180 366 Q 160 370 140 364 Z", WHITE, width=0.45)
    for x in (148, 158, 168):
        k.stroke(f"M {x} 348 L {x} 368", 0.3, taper=False)
    k.stroke("M 138 358 Q 160 360 182 358", 0.3, taper=False)
    k.stroke("M 116 326 L 108 342 L 118 344", 0.4)
    k.shape("M 60 262 L 44 262 L 80 240 L 66 204 L 110 222 L 116 186 L 150 206 L 176 170 L 200 192 L 244 196 L 236 230 L 262 252 "
            "L 222 256 L 200 262 L 186 256 Q 150 260 120 280 L 100 300 L 90 286 Z", HR,
            [(HRH, "M 116 186 L 150 206 L 134 214 Z"), (HRH, "M 176 170 L 200 192 L 184 198 Z"), (HRH, "M 66 204 L 110 222 L 90 230 Z")], width=0.55)
    for d in ("M 100 300 L 108 270 L 122 292 Z", "M 140 282 L 150 262 L 160 286 Z"):
        k.shape(d, HR, width=0.4)
    k.save("sasuke_chidori")


dive()
