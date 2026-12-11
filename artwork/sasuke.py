"""Young Sasuke charging in with a Chidori in his right hand.

Follows a clean anime-style drawing (883 x 1024).  He runs to the right; the scene mirrors him so he faces his
rival.  The Chidori itself is not in the picture: the scene draws it round his hand, at CHIDORI.
"""
import ink
from ink import LINE, WHITE, Drawing

SH, SHS, SHH = (38, 54, 112), (20, 28, 66), (70, 92, 166)
WS, WSS = (224, 226, 232), (172, 174, 186)
BAND, BANDS = (232, 228, 216), (178, 170, 152)
SAN, SANS = (34, 54, 116), (18, 28, 70)
HR, HRH = (24, 26, 40), (70, 76, 110)
SK, SKS, SKH = (250, 214, 184), (222, 166, 136), (255, 234, 214)
MET, METS = (196, 202, 212), (132, 140, 152)
EYE = (204, 30, 40)
globals().update(ink.OVERRIDES)

LW = 2.6
CHIDORI = (552, 490)            # where his hand is, in the reference's own coordinates


def heavier(k):
    line = k._line
    k._line = lambda pts, width, colour, taper=False: line(pts, width * LW, colour, taper)


def chidori():
    k = Drawing(883, 1024)
    heavier(k)
    top, low = (150, 60, 0.985), (0, 560, 0.985)                  # the two 2x views traced from

    # ── the back leg, reaching down behind him ─────────────────────────────
    k.frame(*low)
    k.shape("M 128 110 L 200 110 Q 196 160 176 200 L 120 196 Q 120 150 128 110 Z", SK, [(SKS, "M 170 110 L 200 110 Q 196 160 176 200 L 160 198 Z")], width=1.0)
    k.shape("M 98 178 L 154 206 Q 130 270 110 334 L 60 318 Q 74 250 98 178 Z", BAND, [(BANDS, "M 132 196 L 154 206 Q 130 270 110 334 L 92 328 Z")], width=1.0)
    for y in (220, 245, 270, 295):
        k.stroke(f"M {98 - (y - 200) * 0.3} {y} L {150 - (y - 200) * 0.3} {y + 12}", 0.6, BANDS, taper=False)
    k.shape("M 92 172 L 154 196 L 148 218 L 88 196 Z", SAN, width=0.9)
    k.shape("M 44 296 L 110 318 Q 98 370 82 412 L 58 450 L 8 446 Q 2 420 14 400 Q 30 340 44 296 Z", SAN,
            [(SANS, "M 80 310 L 110 318 Q 98 370 82 412 L 66 410 Q 84 360 80 310 Z")], width=1.0)
    k.shape("M 8 420 Q 30 410 58 424 L 56 446 L 8 446 Z", SK, width=0.8)
    for x in (16, 28, 40):
        k.stroke(f"M {x} 426 L {x} 444", 0.5, taper=False)

    # ── shorts, the front leg bent forward, its wrapped shin and sandal ─────
    k.frame(*top)
    k.shape("M 100 440 Q 200 452 300 455 Q 400 468 440 510 L 430 560 Q 370 576 300 556 Q 210 568 130 620 Q 80 652 40 650 "
            "Q 24 600 40 520 Q 56 470 100 440 Z", WS,
            [(WSS, "M 40 650 Q 80 652 130 620 Q 210 568 300 556 Q 250 552 200 556 Q 120 590 50 600 Z"),
             (WSS, "M 300 470 Q 380 480 430 520 Q 380 500 310 496 Z")], width=1.0)
    for d in ("M 120 500 Q 180 520 250 510", "M 80 560 Q 140 540 200 548", "M 260 470 Q 300 500 340 500"):
        k.stroke(d, 0.7, WSS)
    k.shape("M 360 482 Q 420 470 442 520 Q 440 572 404 586 Q 370 580 360 540 Z", SK,
            [(SKS, "M 360 540 Q 370 580 404 586 Q 430 576 440 550 Q 410 566 380 556 Z"), (SKH, "M 380 486 Q 416 480 432 506 Q 410 494 388 498 Z")], width=1.0)
    k.shape("M 248 542 L 352 548 Q 360 566 350 584 L 248 584 Q 238 562 248 542 Z", BAND, [(BANDS, "M 248 570 L 352 574 L 350 584 L 248 584 Z")], width=1.0)
    for x in (270, 292, 314, 334):
        k.stroke(f"M {x} 544 L {x - 4} 584", 0.6, BANDS, taper=False)
    k.shape("M 236 540 L 258 542 L 260 588 L 234 586 Z", SAN, width=0.8)
    k.shape("M 166 546 L 240 548 Q 246 600 236 640 L 222 664 L 170 664 Q 160 630 166 546 Z", SAN,
            [(SANS, "M 210 550 L 240 548 Q 246 600 236 640 L 222 664 L 206 664 Q 220 600 210 550 Z")], width=1.0)
    k.shape("M 172 634 Q 200 626 226 640 L 222 664 L 172 664 Z", SK, width=0.8)
    for x in (184, 198, 212):
        k.stroke(f"M {x} 640 L {x} 662", 0.5, taper=False)

    # ── the raised arm behind him ──────────────────────────────────────────
    k.shape("M 226 150 Q 160 118 130 150 Q 126 180 140 190 Q 170 200 232 212 Z", SK,
            [(SKS, "M 130 160 Q 126 180 140 190 Q 170 200 232 212 L 228 196 Q 180 190 140 170 Z")], width=1.0)
    k.shape("M 128 162 Q 148 110 184 76 Q 210 84 216 96 Q 186 130 162 182 Z", SK, [(SKS, "M 184 76 Q 210 84 216 96 Q 186 130 162 182 L 150 176 Q 176 120 196 88 Z")], width=1.0)
    k.shape("M 190 82 Q 188 56 214 36 Q 250 26 284 38 Q 290 54 270 62 Q 268 76 272 86 Q 246 104 210 98 Z", SK,
            [(SKS, "M 190 82 Q 196 96 210 98 Q 246 104 272 86 Q 240 90 206 82 Z"), (SKH, "M 214 40 Q 246 32 276 40 Q 246 40 220 50 Z")], width=1.0)
    for d in ("M 232 40 Q 236 56 228 66", "M 252 38 Q 258 54 250 66", "M 266 62 Q 254 70 244 70"):
        k.stroke(d, 0.6)

    # ── the shirt, then the arm thrust forward into the Chidori ────────────
    k.shape("M 176 168 Q 240 150 300 162 Q 380 196 420 242 Q 444 330 424 420 Q 360 462 300 462 L 200 462 Q 140 456 110 442 "
            "Q 62 420 66 400 Q 86 356 150 300 Q 160 230 176 168 Z", SH,
            [(SHS, "M 66 400 Q 62 420 110 442 Q 140 456 200 462 L 300 462 Q 360 462 424 420 Q 430 380 432 350 Q 380 430 300 430 Q 180 430 110 410 Z"),
             (SHS, "M 360 210 Q 420 250 432 330 Q 420 280 370 240 Z"), (SHH, "M 190 176 Q 240 162 290 170 Q 240 180 200 196 Z")], width=1.0)
    for d in ("M 160 300 Q 220 330 300 320", "M 140 360 Q 220 380 330 370", "M 250 200 Q 270 260 260 300"):
        k.stroke(d, 0.7, SHS)
    # ── the head and forward arm, from a 3.2x view whose corner is (380, 90) ──
    k.frame(380, 90, 1.576)
    k.shape("M 30 430 Q 100 410 150 440 Q 190 500 215 572 Q 200 600 160 600 Q 120 580 90 540 Q 50 480 30 430 Z", SH,
            [(SHS, "M 90 540 Q 120 580 160 600 Q 200 600 215 572 Q 170 580 130 550 Q 90 500 60 470 Z")], width=0.65)
    k.shape("M 120 556 Q 164 544 214 578 L 232 642 Q 182 644 134 612 Z", SK, [(SKS, "M 134 612 Q 182 644 232 642 L 226 620 Q 180 624 140 596 Z")], width=0.65)
    k.shape("M 200 592 Q 250 570 300 580 Q 332 610 322 652 Q 292 692 240 682 Q 200 662 200 622 Z", SK,
            [(SKS, "M 200 640 Q 220 676 240 682 Q 292 692 322 652 Q 280 670 240 660 Z")], width=0.65)
    for d in ("M 250 590 Q 280 600 300 616", "M 246 612 Q 276 622 296 640", "M 240 632 Q 266 644 286 660"):
        k.stroke(d, 0.4)
    k.shape("M 100 242 Q 160 210 202 252 Q 232 340 300 362 L 302 432 Q 200 444 130 402 Q 96 320 100 242 Z", SH,
            [(SHS, "M 130 402 Q 200 444 302 432 L 302 416 Q 210 420 150 380 Z"), (SHH, "M 110 250 Q 150 226 190 250 Q 150 246 118 270 Z")], width=0.65)
    k.shape("M 240 356 Q 280 362 302 360 L 302 432 Q 276 426 250 410 Z", (180, 182, 194), width=0.5)
    k.shape("M 150 200 L 134 120 L 166 136 L 180 40 L 210 96 L 240 62 L 262 108 L 300 100 L 330 140 L 380 160 L 410 230 L 420 304 "
            "L 398 280 L 380 322 L 362 300 L 350 392 L 334 340 L 320 300 L 200 290 L 170 262 Z", HR,
            [(HRH, "M 180 40 L 210 96 L 196 104 Z"), (HRH, "M 240 62 L 262 108 L 248 112 Z"), (HRH, "M 300 100 L 330 140 L 312 140 Z")], width=0.65)
    k.shape("M 166 250 Q 186 238 196 262 Q 198 290 186 302 Q 170 302 166 286 Z", SK, [(SKS, "M 168 266 Q 180 270 186 300 Q 172 300 168 286 Z")], width=0.55)
    k.shape("M 196 250 Q 230 238 270 244 L 342 270 Q 352 300 336 332 Q 300 372 260 384 Q 230 382 206 352 Q 190 320 182 282 Z", SK,
            [(SKS, "M 196 250 Q 186 290 206 352 Q 220 370 236 378 Q 206 320 210 260 Z"), (SKH, "M 290 290 Q 320 296 334 300 Q 316 312 296 306 Z")], width=0.65)
    for x, y, w in ((224, 254, 42), (294, 278, 42)):
        k.shape(f"M {x} {y} Q {x + w / 2} {y - 6} {x + w} {y + 6} Q {x + w * 0.7} {y + 18} {x + 6} {y + 12} Z", WHITE, width=0.45)
        k.oval(x + w * 0.5, y + 7, w * 0.2, w * 0.24, EYE)
        k.oval(x + w * 0.5, y + 7, w * 0.07, w * 0.09, LINE)
        k.shape(f"M {x - 4} {y - 8} L {x + w + 6} {y} L {x + w + 4} {y + 6} L {x - 2} {y - 2} Z", LINE, width=0.15)
    k.stroke("M 270 296 L 264 322 L 276 324", 0.4)
    k.stroke("M 236 344 Q 252 340 268 338", 0.45)
    k.shape("M 150 164 Q 260 190 364 230 L 356 282 Q 260 242 164 216 Z", SAN, [(SANS, "M 164 204 Q 260 230 358 268 L 356 282 Q 260 242 164 216 Z")], width=0.65)
    k.shape("M 248 192 L 362 230 Q 366 256 354 282 L 250 252 Q 242 222 248 192 Z", MET,
            [(METS, "M 250 236 L 360 266 L 354 282 L 250 252 Z"), (WHITE, "M 254 198 L 354 232 L 354 240 L 254 206 Z")], width=0.65)
    k.stroke("M 300 214 Q 318 218 314 236 Q 296 244 290 228 Q 294 218 304 224 Q 330 236 344 230", 0.5)
    for x, y in ((258, 204), (352, 236), (258, 240), (348, 270)):
        k.oval(x, y, 3.5, 3.5, METS, LINE, 0.25)
    for d in ("M 200 290 L 230 250 L 226 300 Z", "M 236 254 L 270 248 L 254 290 Z", "M 330 280 L 350 390 L 360 310 Z", "M 380 300 L 420 304 L 400 260 Z"):
        k.shape(d, HR, width=0.5)
    k.save("sasuke_chidori")


chidori()
