"""Naruto (Shippuden) running in, side on, the Rasengan raised behind his head, yelling.

Follows a clean anime-style render (1024 x 739).  He runs to the right, at his rival.  The Rasengan is not in the
picture: the scene draws it at his hand, at RASENGAN.
"""
import ink
from ink import LINE, WHITE, Drawing

OR, ORS, ORH = (238, 126, 48), (190, 84, 30), (252, 166, 92)
BK, BKS, BKH = (44, 44, 52), (24, 24, 30), (96, 100, 112)
HY, HYS, HYH = (240, 210, 70), (206, 160, 40), (252, 238, 150)
SK, SKS, SKH = (250, 214, 184), (222, 164, 134), (255, 234, 214)
MET, METS = (196, 202, 212), (132, 140, 152)
POUCH, POUCHS = (206, 180, 120), (156, 130, 80)
EYE, MOUTH, TONGUE = (60, 120, 210), (110, 26, 36), (210, 90, 96)
globals().update(ink.OVERRIDES)

LW = 2.4
RASENGAN = (356, 176)           # where the ball sits (in the enlarged head and arm), in the reference's coordinates


def heavier(k):
    line = k._line
    k._line = lambda pts, width, colour, taper=False: line(pts, width * LW, colour, taper)


def run():
    k = Drawing(1024, 739)
    heavier(k)
    body, head = (0, 80, 1.0835), (282.5, 118.75, 1.774)         # a 2.2x view of him; his head (4.5x view) drawn 25% larger, about his neck

    k.frame(*body)
    # the back leg, stretched out behind
    k.shape("M 268 378 Q 300 384 332 410 Q 290 440 250 472 Q 200 512 168 544 Q 130 582 108 604 L 80 616 Q 60 600 62 588 "
            "Q 96 548 130 510 Q 170 460 216 410 Q 240 386 268 378 Z", OR,
            [(ORS, "M 62 588 Q 96 548 130 510 Q 170 460 216 410 Q 236 400 250 404 Q 200 450 160 500 Q 120 550 80 598 Z"),
             (ORH, "M 260 386 Q 290 392 310 404 Q 280 400 256 396 Z")], width=1.0)
    k.stroke("M 220 430 Q 190 470 170 500", 0.7)
    k.shape("M 66 590 L 96 606 L 100 624 L 70 620 Z", BK, width=0.8)
    k.shape("M 50 610 L 92 616 Q 96 650 80 690 L 60 706 Q 30 712 22 696 Q 30 660 50 610 Z", BK,
            [(BKH, "M 56 620 L 76 622 Q 70 650 60 680 Q 58 650 56 620 Z")], width=1.0)
    k.shape("M 24 690 Q 44 684 62 700 L 58 708 Q 36 714 22 704 Z", SK, width=0.7)

    # the pouch at his back, the jacket, its black hem
    k.shape("M 214 338 Q 244 330 270 342 L 268 400 Q 240 412 216 404 Z", POUCH, [(POUCHS, "M 216 380 Q 240 390 268 380 L 268 400 Q 240 412 216 404 Z")], width=1.0)
    k.shape("M 300 180 Q 340 150 382 150 Q 430 200 456 300 Q 450 350 430 380 Q 380 396 330 394 Q 284 376 272 330 Q 268 250 300 180 Z", OR,
            [(ORS, "M 272 330 Q 284 376 330 394 Q 300 372 296 330 Q 290 290 300 250 Z"), (ORH, "M 400 300 Q 430 320 440 350 Q 420 330 400 320 Z")], width=1.0)
    k.shape("M 300 180 Q 340 150 382 150 Q 420 190 446 250 Q 420 290 380 300 Q 330 270 306 240 Z", BK,
            [(BKH, "M 320 172 Q 350 158 376 160 Q 350 168 328 184 Z")], width=1.0)
    k.shape("M 310 300 Q 380 320 452 330 L 448 352 Q 380 344 312 322 Z", BK, width=0.8)
    k.stroke("M 440 270 Q 400 330 360 392", 0.9, (230, 230, 236), taper=False)          # the zip
    k.shape("M 268 330 Q 330 350 412 384 L 404 398 Q 330 378 266 352 Z", BK, [(BKH, "M 280 336 Q 330 352 400 380 Q 330 360 282 346 Z")], width=0.9)

    # the front leg, knee up, shin swung back under him
    k.shape("M 312 392 Q 400 416 470 474 Q 482 512 470 534 Q 430 544 360 522 Q 316 476 312 392 Z", OR,
            [(ORS, "M 360 522 Q 430 544 470 534 Q 480 516 478 500 Q 430 520 380 506 Z"), (ORH, "M 340 404 Q 400 420 450 460 Q 400 432 346 416 Z")], width=1.0)
    for d in ("M 360 440 Q 400 460 440 490", "M 340 470 Q 370 490 400 510"):
        k.stroke(d, 0.7)
    k.shape("M 436 500 Q 458 520 448 544 L 344 558 Q 322 548 322 534 Z", OR, [(ORS, "M 344 558 L 448 544 Q 456 534 454 524 Q 400 540 340 542 Z")], width=1.0)
    k.shape("M 300 524 L 342 530 L 344 560 L 302 556 Z", BK, width=0.8)
    k.shape("M 256 540 L 306 532 Q 324 546 320 568 Q 306 592 282 612 Q 262 614 254 600 Q 248 570 256 540 Z", BK,
            [(BKH, "M 262 548 L 290 542 Q 278 570 266 596 Q 260 570 262 548 Z")], width=1.0)
    k.shape("M 258 594 Q 278 590 296 604 L 284 614 Q 266 618 256 606 Z", SK, width=0.7)

    # the fist pulled in at his chest
    k.shape("M 386 364 Q 410 356 428 366 L 424 404 Q 404 410 388 402 Z", BK, width=0.9)
    k.shape("M 414 370 Q 440 360 456 374 Q 460 396 448 410 Q 428 416 416 404 Z", SK,
            [(SKS, "M 416 396 Q 428 414 448 410 Q 458 400 458 390 Q 440 404 420 392 Z")], width=0.9)
    k.stroke("M 432 372 Q 436 386 430 400", 0.5)
    k.stroke("M 444 374 Q 448 388 442 402", 0.5)

    # ── the arm raised behind his head, the head itself ────────────────────
    k.frame(*head)
    k.shape("M 0 96 Q 40 84 70 120 Q 80 170 60 210 Q 30 220 0 200 Z", BK, [(BKS, "M 0 170 Q 30 190 60 200 Q 60 210 40 214 Q 20 214 0 200 Z")], width=0.45)
    k.shape("M 40 110 Q 50 70 76 50 Q 100 58 110 74 Q 96 110 84 160 Q 66 176 50 166 Z", SK,
            [(SKS, "M 84 70 Q 104 70 110 74 Q 96 110 84 160 Q 70 170 60 166 Q 90 120 84 70 Z")], width=0.45)
    k.shape("M 66 50 Q 76 30 100 30 Q 126 34 128 52 Q 120 70 100 74 Q 78 74 66 50 Z", SK,
            [(SKH, "M 76 40 Q 96 32 116 38 Q 96 40 80 50 Z")], width=0.45)
    k.shape("M 160 240 Q 200 230 240 250 L 250 300 Q 200 310 166 296 Z", BK, [(BKH, "M 170 248 Q 200 240 232 254 Q 200 254 176 262 Z")], width=0.45)
    k.shape("M 150 236 L 120 150 L 160 162 L 176 96 L 206 132 L 214 60 L 246 104 L 270 52 L 286 92 L 306 46 L 320 98 L 350 88 "
            "L 336 126 L 364 150 L 332 156 L 300 132 L 236 120 L 200 150 L 196 220 Z", HY,
            [(HYS, "M 150 236 L 120 150 L 160 162 L 180 180 L 196 220 Z"), (HYH, "M 214 60 L 246 104 L 226 110 Z"), (HYH, "M 270 52 L 286 92 L 272 96 Z")], width=0.45)
    k.shape("M 176 158 Q 196 148 210 168 Q 214 196 200 206 Q 182 206 176 188 Z", SK, [(SKS, "M 180 172 Q 194 176 200 204 Q 184 204 180 190 Z")], width=0.4)
    k.shape("M 206 120 Q 262 100 330 120 L 336 160 Q 330 180 322 190 L 332 206 Q 322 250 300 270 Q 280 286 256 282 Q 226 276 212 250 "
            "Q 196 220 200 180 Z", SK,
            [(SKS, "M 206 140 Q 200 200 214 250 Q 226 272 246 280 Q 216 230 220 150 Z"), (SKH, "M 290 150 Q 320 150 330 166 Q 310 166 296 172 Z")], width=0.45)
    k.shape("M 256 194 Q 290 180 326 196 Q 322 240 296 258 Q 266 262 254 236 Z", MOUTH,
            [(TONGUE, "M 262 234 Q 286 226 304 240 Q 296 256 278 256 Q 264 252 262 234 Z"), (WHITE, "M 258 196 Q 290 184 324 198 L 322 206 Q 290 194 260 206 Z")], width=0.45)
    k.shape("M 268 142 Q 284 134 300 144 Q 296 160 278 160 Z", WHITE, width=0.35)
    k.oval(287, 150, 7, 8, EYE)
    k.oval(288, 150, 3, 3.6, LINE)
    k.shape("M 262 132 L 304 136 L 302 142 L 264 140 Z", LINE, width=0.15)
    k.oval(322, 164, 4, 6, EYE)
    for dy in (0, 10, 20):
        k.stroke(f"M 226 {188 + dy} L 250 {184 + dy}", 0.35, taper=False)
    k.shape("M 214 96 Q 280 78 344 112 L 334 160 Q 280 128 220 140 Z", BK, width=0.45)
    k.shape("M 266 92 L 336 112 Q 340 132 332 152 L 266 134 Q 262 112 266 92 Z", MET,
            [(METS, "M 266 122 L 334 140 L 332 152 L 266 134 Z"), (WHITE, "M 270 96 L 330 114 L 330 120 L 270 102 Z")], width=0.45)
    k.stroke("M 298 110 Q 310 112 308 124 Q 296 128 292 118 Q 296 112 302 116 Q 318 122 326 118", 0.35)
    k.shape("M 196 218 L 210 244 L 184 236 Z", HY, width=0.35)
    k.save("naruto_rasengan")


run()
