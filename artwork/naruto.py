"""Naruto lunging forward with a Rasengan held out in both hands.

Follows a clean anime-style drawing (756 x 1057).  He runs at the viewer and to the left; the scene mirrors him so
he faces his rival.  The Rasengan itself is not in the picture: the scene draws it between his hands, at RASENGAN.
"""
import ink
from ink import LINE, WHITE, Drawing

OR, ORS, ORD, ORH = (240, 128, 56), (196, 92, 44), (150, 64, 32), (252, 166, 98)
BL, BLS, BLH = (34, 58, 120), (18, 30, 72), (62, 98, 170)
HY, HYS, HYH = (236, 208, 72), (204, 162, 44), (250, 236, 146)
SK, SKS, SKH = (250, 214, 184), (226, 168, 138), (255, 234, 214)
MET, METS = (196, 202, 212), (132, 140, 152)
EYE, RED, STRAP, CORD = (70, 124, 204), (200, 44, 44), (130, 80, 50), (204, 184, 112)
globals().update(ink.OVERRIDES)

LW = 2.6
RASENGAN = (132, 416)           # where the ball sits, in the reference's own coordinates


def heavier(k):
    line = k._line
    k._line = lambda pts, width, colour, taper=False: line(pts, width * LW, colour, taper)


def rasengan():
    k = Drawing(756, 1057)
    heavier(k)
    left, right, low = (0, 0, 0.985), (330, 0, 0.985), (150, 520, 0.985)        # the three 2x views traced from

    # ── the leg he is running on ───────────────────────────────────────────
    k.frame(*low)
    k.shape("M 120 0 L 420 0 Q 400 60 360 120 Q 330 180 322 240 Q 300 270 250 264 Q 208 252 200 220 Q 198 150 160 120 Q 122 100 120 0 Z", OR,
            [(ORS, "M 322 240 Q 300 270 250 264 Q 208 252 200 220 Q 240 236 290 230 Q 320 210 340 160 Z"),
             (ORS, "M 160 120 Q 198 150 200 220 Q 180 160 140 130 Z"), (ORH, "M 260 20 Q 320 30 380 20 Q 330 50 270 50 Z")], width=1.0)
    for d in ("M 220 150 Q 260 170 310 160", "M 210 190 Q 250 210 300 200", "M 300 60 Q 300 110 280 150"):
        k.stroke(d, 0.7)
    k.shape("M 202 268 L 262 262 L 262 312 L 206 314 Z", SK, [(SKS, "M 240 264 L 262 262 L 262 312 L 244 313 Z")], width=1.0)
    k.shape("M 190 282 L 268 300 Q 276 360 264 420 L 276 456 Q 272 486 250 490 L 180 488 Q 170 470 176 440 Q 180 360 190 282 Z", BL,
            [(BLS, "M 240 296 L 268 300 Q 276 360 264 420 L 276 456 Q 272 486 250 490 L 236 488 Q 252 400 240 296 Z"),
             (BLH, "M 196 300 L 214 306 Q 208 380 200 440 Q 196 370 196 300 Z")], width=1.0)
    k.stroke("M 186 344 Q 226 356 270 352", 0.7, BLS)
    k.shape("M 182 432 Q 222 420 270 440 Q 276 460 262 468 L 190 468 Q 178 456 182 432 Z", SK, [(SKS, "M 186 456 L 262 458 L 262 468 L 190 468 Z")], width=0.9)
    for x in (204, 224, 242, 258):
        k.stroke(f"M {x} 444 L {x - 2} 466", 0.6, taper=False)
    k.shape("M 112 0 Q 100 60 132 128 Q 162 146 202 122 L 222 0 Z", ORS, [(ORD, "M 112 0 Q 100 60 132 128 Q 120 70 130 0 Z")], width=1.0)

    # ── jacket body, then the blue of his back round the head ───────────────
    k.frame(*left)
    k.shape("M 200 212 Q 260 200 300 262 Q 330 400 380 462 L 470 470 Q 560 470 600 500 Q 608 600 562 682 Q 524 742 482 790 "
            "Q 420 802 360 790 Q 340 700 300 640 Q 240 590 200 540 Z", OR,
            [(ORS, "M 560 500 Q 610 560 596 620 Q 570 700 520 750 Q 482 790 470 796 Q 540 700 560 500 Z"),
             (ORS, "M 300 640 Q 340 700 360 790 Q 390 798 410 798 Q 380 700 330 640 Z"),
             (ORH, "M 380 480 Q 440 490 500 486 Q 440 504 390 500 Z")], width=1.0)
    k.stroke("M 470 480 Q 450 620 420 790", 0.9, ORD)                 # the zip
    for d in ("M 390 560 Q 410 640 400 720", "M 520 540 Q 540 610 520 700", "M 330 520 Q 360 580 350 640"):
        k.stroke(d, 0.7)
    k.frame(*right)
    k.shape("M -60 130 Q 0 50 130 55 Q 250 70 300 200 Q 306 380 252 522 L 120 522 Q 40 420 -40 340 Z", BL,
            [(BLS, "M 250 150 Q 300 220 300 320 Q 290 440 252 522 L 220 522 Q 280 380 250 150 Z"), (BLH, "M 20 70 Q 100 56 170 70 Q 100 72 30 90 Z")], width=1.0)

    # the raised arm: big sleeve, wrist, the hand curled over the ball
    k.frame(*left)
    k.shape("M 60 100 Q 90 50 150 38 Q 220 30 262 58 Q 292 110 272 180 Q 252 212 210 214 Q 160 202 120 176 Q 80 166 62 150 Z", OR,
            [(ORS, "M 62 150 Q 80 166 120 176 Q 160 202 210 214 Q 252 212 272 180 Q 230 196 180 186 Q 120 170 70 136 Z"),
             (ORH, "M 100 60 Q 160 42 230 48 Q 160 56 110 76 Z")], width=1.0)
    for d in ("M 64 128 Q 112 144 168 188", "M 72 156 Q 120 166 172 204", "M 200 80 Q 230 120 240 170"):
        k.stroke(d, 0.7)
    k.shape("M 82 190 Q 122 202 162 212 L 152 262 Q 122 264 96 256 Z", SK, [(SKS, "M 140 208 L 162 212 L 152 262 L 136 262 Z")], width=1.0)
    k.shape("M 50 332 Q 40 300 70 270 Q 100 246 140 240 Q 176 246 206 282 Q 216 312 200 346 Q 170 332 150 322 Q 110 320 80 332 Q 66 352 50 332 Z", SK,
            [(SKS, "M 50 332 Q 66 352 80 332 Q 110 320 150 322 Q 170 332 200 346 Q 210 330 212 310 Q 170 316 120 306 Q 80 310 56 316 Z"),
             (SKH, "M 80 268 Q 110 250 140 250 Q 110 262 88 280 Z")], width=1.0)
    for d in ("M 102 256 Q 122 300 112 332", "M 76 282 Q 70 320 58 340", "M 132 250 Q 152 290 148 322", "M 166 262 Q 182 300 176 330"):
        k.stroke(d, 0.6)
    k.shape("M 104 244 Q 120 236 134 248 Q 136 270 126 286 Q 110 288 104 270 Z", SK, [(SKH, "M 110 248 Q 122 244 128 254 Q 118 252 112 258 Z")], width=0.8)

    # the other arm: sleeve and the palm under the ball
    k.shape("M 198 432 Q 260 410 302 430 Q 322 500 302 562 Q 270 582 240 562 Q 230 502 198 472 Z", OR,
            [(ORS, "M 240 562 Q 270 582 302 562 Q 312 530 310 500 Q 290 540 250 546 Z")], width=1.0)
    k.shape("M 210 540 Q 260 530 300 552 L 296 590 Q 256 576 214 582 Z", WHITE, [((200, 204, 214), "M 214 566 Q 256 562 298 576 L 296 590 Q 256 576 214 582 Z")], width=0.9)
    k.shape("M 110 512 Q 150 492 200 470 Q 240 452 272 460 Q 282 500 252 540 Q 200 560 150 560 Q 115 548 110 512 Z", SK,
            [(SKS, "M 110 512 Q 115 548 150 560 Q 200 560 252 540 Q 210 546 160 540 Q 124 530 110 512 Z")], width=1.0)
    for d in ("M 122 520 Q 152 530 192 524", "M 128 540 Q 162 548 202 540", "M 150 500 Q 180 506 214 498"):
        k.stroke(d, 0.6)

    # ── head ───────────────────────────────────────────────────────────────
    k.frame(*right)
    k.shape("M -42 300 Q -30 270 20 330 L 190 345 Q 212 372 200 402 Q 170 452 120 466 Q 60 470 0 452 Q -32 420 -42 300 Z", SK,
            [(SKS, "M 150 350 Q 210 372 200 402 Q 170 452 120 466 Q 170 420 150 350 Z"), (SKH, "M -30 320 Q -20 300 0 330 Q -10 340 -20 360 Z")], width=1.0)
    k.shape("M 186 330 Q 214 318 224 344 Q 228 380 206 402 Q 192 404 186 392 Z", SK, [(SKS, "M 196 330 Q 220 336 218 370 Q 210 392 200 396 Q 212 360 196 330 Z")], width=0.9)
    k.shape("M 182 330 Q 232 300 264 320 Q 272 362 242 402 Q 202 412 176 396 Z", WHITE, [((196, 200, 212), "M 230 316 Q 266 326 262 360 Q 252 392 236 400 Q 254 350 230 316 Z")], width=1.0)
    for x, y, w in ((4, 334, 46), (108, 370, 56)):                 # eyes
        k.shape(f"M {x} {y} Q {x + w / 2} {y - 10} {x + w} {y + 2} Q {x + w * 0.8} {y + 18} {x + w * 0.3} {y + 16} Q {x + 4} {y + 10} {x} {y} Z", WHITE, width=0.8)
        k.oval(x + w * 0.55, y + 5, w * 0.22, w * 0.27, EYE)
        k.oval(x + w * 0.57, y + 5, w * 0.09, w * 0.12, LINE)
        k.oval(x + w * 0.5, y + 1, w * 0.05, w * 0.05, WHITE)
        k.shape(f"M {x - 4} {y - 6} Q {x + w / 2} {y - 22} {x + w + 6} {y - 6} L {x + w + 4} {y} Q {x + w / 2} {y - 12} {x - 2} {y} Z", LINE, width=0.2)
    k.shape("M 4 404 Q 50 396 94 412 Q 92 434 70 446 Q 30 444 8 430 Z", WHITE, [((200, 200, 206), "M 8 424 Q 40 432 90 424 L 88 432 Q 40 440 10 432 Z")], width=1.0)
    for x in (22, 40, 58, 76):
        k.stroke(f"M {x} {402 + (x - 4) * 0.1} L {x} {440 - abs(x - 46) * 0.2}", 0.5, taper=False)
    k.stroke("M 6 420 Q 50 422 92 422", 0.5, taper=False)
    for dy in (-10, 0, 10):                                         # whisker marks
        k.stroke(f"M -30 {392 + dy} L -6 {396 + dy}", 0.6, taper=False)
        k.stroke(f"M 136 {410 + dy} L 166 {404 + dy}", 0.6, taper=False)
    k.stroke("M 56 372 L 50 392 L 60 394", 0.6)

    k.shape("M -20 330 L -42 210 L -26 128 L 10 150 L 40 160 L 60 95 L 100 115 L 110 60 L 150 100 L 170 70 L 200 115 L 240 105 "
            "L 225 150 L 300 145 L 255 185 L 318 195 L 268 225 L 300 260 L 255 270 L 270 300 L 215 300 L 200 336 L 175 300 L 150 320 "
            "L 140 290 L 100 290 L 60 270 L 30 250 L 20 300 Z", HY,
            [(HYS, "M 300 260 L 255 270 L 270 300 L 215 300 L 200 336 L 175 300 L 150 320 L 140 290 Q 220 260 300 260 Z"),
             (HYS, "M -20 330 L -42 210 L -26 128 L -10 200 L 0 300 Z"),
             (HYH, "M 110 60 L 150 100 L 120 130 Z"), (HYH, "M 60 95 L 100 115 L 70 140 Z")], width=1.0)
    k.shape("M -22 252 Q 100 238 232 300 L 216 352 Q 100 302 -12 302 Z", BL, [(BLS, "M -12 290 Q 100 290 220 340 L 216 352 Q 100 302 -12 302 Z")], width=1.0)
    k.shape("M 20 246 L 190 266 Q 202 300 186 346 L 20 330 Q 8 290 20 246 Z", MET,
            [(METS, "M 20 310 L 190 330 L 186 346 L 20 330 Z"), (WHITE, "M 30 256 L 180 272 L 178 280 L 30 264 Z")], width=1.0)
    for x, y in ((34, 262), (176, 276), (34, 316), (174, 332)):
        k.oval(x, y, 4, 4, METS, LINE, 0.4)
    k.stroke("M 104 284 Q 120 290 116 306 Q 100 318 88 304 Q 84 292 98 290 Q 108 292 104 302 Q 136 312 150 300", 0.9)

    # the swirl on his back, the strap and the scroll
    k.oval(196, 480, 56, 44, WHITE, LINE, 1.0)
    k.stroke("M 196 480 Q 210 472 214 486 Q 206 500 188 494 Q 176 476 196 462 Q 224 456 232 482 Q 228 512 192 512 Q 156 504 158 476", 0.9, RED)
    for x, y in ((118, 484), (252, 444)):
        k.shape(f"M {x - 14} {y - 10} L {x + 14} {y - 14} L {x + 16} {y + 38} L {x - 12} {y + 42} Z", STRAP, width=0.9)
        k.oval(x, y - 16, 9, 9, (214, 190, 120), LINE, 0.6)
    k.stroke("M 124 530 Q 170 600 240 588 Q 286 560 300 522", 1.2, CORD, taper=False)
    k.shape("M 292 506 L 392 500 Q 400 512 394 524 L 294 530 Z", WHITE, width=0.9)
    for x in (290, 390):
        k.shape(f"M {x - 6} 500 L {x + 10} 498 L {x + 12} 530 L {x - 4} 532 Z", RED, width=0.8)
    k.save("naruto_rasengan")


rasengan()
