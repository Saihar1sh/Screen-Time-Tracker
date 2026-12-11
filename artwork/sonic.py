"""Sonic, drawn fresh from the classic thumbs-up artwork (400 px wide copy).  He faces left; the app mirrors him.

One head for every pose; each pose adds its own body.  POSE: point, stand, tap, run0-run3, spin0-spin2, head.
"""
import math

import ink
from ink import WHITE, Drawing

POSE = "point"
globals().update(ink.OVERRIDES)

K = (10, 8, 18)                                                      # ink
BL, BLS, BLH = (8, 32, 180), (3, 12, 108), (66, 128, 240)
SK, SKS, SKH = (255, 206, 128), (232, 152, 66), (255, 232, 176)
RD, RDS, RDH = (232, 8, 10), (150, 0, 8), (255, 108, 60)
GL, GLS = (252, 252, 254), (192, 197, 212)
GOLD, GOLDS, SOLE, SOLES = (252, 200, 10), (200, 128, 0), (142, 144, 154), (92, 94, 106)

k = Drawing(440, 501, out=2, ss=3)
k.origin = (40, 0)                                                   # room for the running stride
A, B, C, D, Q = (0, 0, 2), (80, 0, 3.2), (0, 120, 3.2), (20, 310, 2.5), (150, 0, 3.2)


def inked(d, fill, shades=(), width=2.0):
    k.shape(d, fill, shades, width=width, line=K)


def line(d, width=1.8, colour=K):
    k.stroke(d, width, colour)


def tube(spine, fill, shade, light=None, side=1, width=1.8):
    k.finger(spine, fill, shade, light, side=side, width=width, line=K)


# ── head ─────────────────────────────────────────────────────────────────
def head():
    k.frame(*B)
    inked("M 26 296 Q 112 292 196 336 L 200 450 Q 84 404 26 296 Z", BL, [(BLS, "M 40 306 Q 110 330 160 420 Q 90 390 40 306 Z")])
    k.frame(*Q)
    skull = ("M -60 330 Q 0 232 108 208 Q 190 140 290 160 C 420 140 620 190 745 326 Q 650 332 556 296 "
             "C 680 370 772 520 752 700 Q 690 668 640 580 Q 618 566 596 566 C 660 720 640 900 470 957 "
             "Q 480 880 420 800 Q 370 735 300 726 Q 200 700 120 640 Q -20 600 -90 520 Q -100 420 -60 330 Z")
    inked(skull, BL, [
        (BLS, "M 330 275 Q 440 262 556 296 Q 640 330 745 326 Q 620 372 470 330 Q 390 310 330 275 Z"),
        (BLS, "M 470 470 Q 540 540 596 566 Q 640 575 690 640 Q 600 640 540 580 Q 490 540 470 470 Z"),
        (BLS, "M 330 640 Q 420 700 470 790 Q 500 880 470 957 Q 420 880 360 780 Q 320 720 280 700 Z"),
        (BLH, "M 200 170 C 400 140 610 190 728 308 C 600 220 420 180 200 196 Z"),
        (BLH, "M 600 340 C 700 420 760 540 748 676 C 730 540 680 440 580 352 Z"),
        (BLH, "M 610 600 C 650 720 620 880 495 944 C 600 860 625 740 596 600 Z")], width=2.4)
    inked("M 104 232 Q 146 92 270 44 Q 304 130 288 246 Q 200 214 104 232 Z", BL, width=2.2)
    inked("M 163 207 Q 188 138 247 112 Q 264 168 252 224 Q 206 206 163 207 Z", SK, [(SKS, "M 247 112 Q 264 168 252 224 L 236 214 Q 246 168 232 126 Z")], width=1.4)
    line("M 330 360 Q 420 420 430 520", 2.2, BLS)

    k.frame(*B)
    # the eyes: one white mass, split by the brow ridge that drops to the nose
    inked("M 172 462 Q 168 372 262 308 Q 330 270 372 306 Q 412 346 406 426 Q 408 470 440 478 Q 380 512 300 530 Q 262 548 244 590 Q 192 550 172 462 Z", WHITE,
          [(GLS, "M 262 308 Q 330 270 372 306 Q 396 330 402 366 Q 370 310 320 306 Q 290 308 262 330 Z")], width=2.2)
    for cx, cy, rx, ry in ((372, 456, 29, 62), (222, 536, 18, 32)):
        k.oval(cx, cy, rx, ry, (30, 150, 54), K, 1.6)
        k.oval(cx + rx * 0.05, cy + ry * 0.16, rx * 0.74, ry * 0.7, (118, 214, 60))
        k.oval(cx + rx * 0.18, cy + ry * 0.02, rx * 0.5, ry * 0.56, (6, 14, 8))
        k.oval(cx - rx * 0.1, cy - ry * 0.34, rx * 0.22, ry * 0.16, WHITE)
    inked("M 136 372 Q 188 350 232 396 Q 268 440 262 512 Q 258 556 228 592 Q 224 532 192 486 Q 140 440 136 372 Z", BL,
          [(BLH, "M 150 376 Q 196 372 226 408 Q 250 440 250 490 Q 232 430 190 400 Q 170 386 150 376 Z")], width=2.2)
    line("M 238 336 Q 296 270 372 278", 2.6)
    # muzzle, nose, smirk
    inked("M 236 578 Q 282 532 352 536 Q 422 522 446 468 Q 498 438 540 470 Q 566 540 524 610 Q 474 664 376 658 Q 286 654 244 614 Q 230 596 236 578 Z", SK,
          [(SKS, "M 244 614 Q 300 640 380 640 Q 480 636 540 556 Q 548 600 524 610 Q 474 664 376 658 Q 286 654 244 614 Z"),
           (SKH, "M 292 558 Q 350 546 420 540 Q 470 500 500 462 Q 470 530 410 558 Q 350 570 292 558 Z")], width=2.2)
    inked("M 144 598 Q 146 576 196 576 Q 238 560 257 566 Q 254 600 218 612 Q 156 628 144 598 Z", (16, 14, 22), width=1.6)
    k.oval(190, 587, 19, 9, WHITE)
    line("M 380 602 Q 444 590 478 534", 2.6)
    line("M 456 508 Q 492 498 496 546", 2.4)


# ── torso and the quills down his back ───────────────────────────────────
def torso():
    k.frame(*C)
    inked("M 372 330 Q 470 236 640 256 Q 740 330 772 446 Q 800 520 788 590 Q 740 566 704 520 Q 736 610 696 676 Q 668 640 636 624 "
          "Q 626 680 540 700 Q 450 712 400 660 Q 350 560 340 440 Z", BL,
          [(BLS, "M 640 400 Q 700 440 704 520 Q 736 570 788 590 Q 720 584 680 540 Q 650 480 640 400 Z"),
           (BLS, "M 540 520 Q 620 560 636 624 Q 660 640 696 676 Q 626 660 590 616 Q 560 580 540 520 Z"),
           (BLH, "M 650 270 Q 740 340 770 450 Q 784 500 786 560 Q 760 440 700 350 Q 670 300 630 262 Z")], width=2.2)
    line("M 640 330 Q 700 420 704 520", 2.0)
    line("M 580 440 Q 640 520 636 624", 2.0)


# ── legs and shoes ───────────────────────────────────────────────────────
def shoe(view, pivot, shift=(0, 0), angle=0.0):
    """The left shoe of the artwork, ankle at view point (370, 262), re-placed anywhere."""
    k.frame(*view)
    k.move(angle, pivot, shift)
    inked("M 56 412 Q 62 384 112 348 Q 150 296 236 272 Q 296 238 366 258 Q 462 268 474 340 L 468 386 Q 380 398 280 404 Q 180 414 56 412 Z", RD,
          [(RDS, "M 366 258 Q 462 268 474 340 L 468 386 Q 430 392 400 394 Q 450 340 420 290 Q 400 265 366 258 Z"),
           (RDH, "M 130 342 Q 180 292 250 276 Q 330 262 390 280 Q 300 282 240 298 Q 180 316 130 342 Z"),
           ((246, 130, 10), "M 90 392 Q 250 396 466 368 L 466 388 Q 280 408 90 410 Z")], width=2.4)
    inked("M 156 322 Q 196 280 254 268 Q 232 320 246 392 L 176 398 Q 180 350 156 322 Z", GL, [(GLS, "M 156 322 Q 180 350 176 398 L 196 396 Q 198 350 176 312 Z")], width=1.8)
    inked("M 54 408 Q 180 410 280 402 Q 400 394 468 378 Q 482 420 464 434 Q 420 446 300 442 L 78 436 Q 44 434 54 408 Z", SOLE,
          [(SOLES, "M 54 424 Q 200 430 300 428 Q 420 428 468 414 L 464 434 Q 420 446 300 442 L 78 436 Q 54 434 54 424 Z")], width=2.0)
    inked("M 148 330 L 272 320 Q 282 360 276 396 L 150 404 Q 142 366 148 330 Z", GOLD, [(GOLDS, "M 150 388 L 276 380 L 276 396 L 150 404 Z")], width=2.2)
    inked("M 184 352 Q 214 344 240 350 Q 246 366 238 376 Q 212 382 188 378 Q 180 364 184 352 Z", GL, width=1.8)
    k.move()


def sock(view, pivot=(0, 0), shift=(0, 0), angle=0.0):
    k.frame(*view)
    k.move(angle, pivot, shift)
    inked("M 292 192 Q 326 150 400 164 Q 458 160 466 204 Q 478 262 412 274 Q 334 292 300 256 Q 272 224 292 192 Z", GL,
          [(GLS, "M 296 236 Q 330 262 400 252 Q 450 246 466 214 Q 478 262 412 274 Q 334 292 300 256 Z")], width=2.4)
    line("M 330 214 Q 380 190 420 214 Q 390 224 380 240", 2.4)
    k.move()


def standing_legs(tap=0.0):
    k.frame(*D)
    inked("M 322 -40 L 376 -40 L 404 170 L 336 180 Z", BL, [(BLS, "M 322 -40 L 342 -40 L 362 176 L 336 180 Z"), (BLH, "M 366 -40 L 376 -40 L 404 170 L 392 168 Z")])
    inked("M 414 30 L 470 14 L 528 166 L 462 190 Z", BL, [(BLS, "M 414 30 L 434 24 L 486 182 L 462 190 Z"), (BLH, "M 460 18 L 470 14 L 528 166 L 514 168 Z")])
    # far shoe, toe pointing the other way
    k.frame(*D)
    inked("M 478 330 Q 486 272 590 256 Q 680 248 722 268 Q 778 232 800 240 Q 812 300 794 372 Q 780 412 700 418 L 482 404 Z", RD,
          [(RDS, "M 478 330 Q 486 290 520 272 Q 500 340 530 400 L 482 404 Z"), (RDH, "M 540 272 Q 620 250 710 272 Q 630 268 560 290 Z"),
           ((246, 130, 10), "M 482 388 Q 640 408 794 374 L 794 390 Q 640 422 482 406 Z")], width=2.4)
    inked("M 636 258 Q 692 256 708 292 L 770 322 L 700 350 Q 690 292 636 258 Z", GL, width=1.8)
    inked("M 478 382 Q 590 404 700 410 Q 778 402 796 372 Q 806 408 782 424 Q 742 446 700 442 L 500 434 Q 466 428 478 382 Z", SOLE,
          [(SOLES, "M 482 420 Q 640 436 790 408 Q 760 444 700 442 L 500 434 Q 482 430 482 420 Z")], width=2.0)
    inked("M 688 342 L 776 328 Q 790 364 784 398 L 698 414 Q 686 378 688 342 Z", GOLD, [(GOLDS, "M 696 398 L 784 382 L 784 398 L 698 414 Z")], width=2.2)
    inked("M 714 360 Q 740 350 762 354 Q 766 372 756 382 Q 736 388 718 386 Q 710 372 714 360 Z", GL, width=1.8)
    k.frame(*D)
    inked("M 456 176 Q 516 144 590 164 Q 628 198 614 244 Q 560 252 536 268 Q 500 296 468 280 Q 440 220 456 176 Z", GL,
          [(GLS, "M 464 250 Q 520 262 614 232 L 614 244 Q 560 252 536 268 Q 500 296 468 280 Z")], width=2.4)
    line("M 484 224 Q 530 196 588 212 Q 550 218 536 236", 2.4)
    heel = (D[0] + 440 / D[2], D[1] + 420 / D[2])
    sock(D, heel, (0, 0), tap)
    shoe(D, heel, (0, 0), tap)


# ── arms and hands ───────────────────────────────────────────────────────
def hip_arm():
    """Near arm, elbow out, fist resting on the hip."""
    k.frame(*C)
    for spine in (((428, 540, 32), (370, 524, 30), (322, 548, 22)), ((420, 592, 34), (350, 582, 32), (302, 600, 22)), ((428, 646, 32), (368, 648, 28), (322, 650, 20))):
        tube(list(spine), GL, GLS, side=-1)
    inked("M 372 626 Q 380 560 430 528 Q 470 500 524 520 Q 580 548 578 616 Q 566 696 492 708 Q 424 712 390 678 Q 366 656 372 626 Z", GL,
          [(GLS, "M 390 660 Q 440 692 510 680 Q 566 660 578 616 Q 566 696 492 708 Q 424 712 390 660 Z")], width=2.2)
    line("M 400 590 Q 430 620 424 668", 2.2)
    inked("M 346 336 Q 380 304 470 292 Q 570 262 648 256 Q 672 272 656 294 Q 580 322 482 350 Q 462 368 476 396 L 508 438 L 436 470 Q 372 400 346 336 Z", SK,
          [(SKS, "M 346 336 Q 372 400 436 470 L 462 458 Q 400 390 386 344 Q 390 326 404 316 Q 366 318 346 336 Z"), (SKH, "M 420 308 Q 540 282 646 266 Q 540 300 440 320 Z")], width=2.4)
    inked("M 388 428 Q 440 372 512 386 Q 566 410 566 462 Q 566 508 512 520 Q 440 536 394 500 Q 372 462 388 428 Z", GL,
          [(GLS, "M 394 486 Q 450 506 520 490 Q 560 478 566 452 Q 566 508 512 520 Q 440 536 394 500 Z")], width=2.4)
    line("M 392 450 Q 440 482 506 470 Q 548 460 560 436", 2.2)
    line("M 470 486 Q 500 500 526 488", 2.0)


def thumbs_up():
    k.frame(*C)
    inked("M 300 372 Q 366 380 398 452 L 352 470 Q 330 420 296 404 Z", SKS, width=2.0)
    tube([(228, 352, 52), (206, 262, 38), (192, 170, 34), (196, 122, 32)], GL, GLS, side=-1, width=2.4)
    inked("M 160 266 Q 230 262 262 322 Q 316 340 318 398 Q 316 470 240 484 Q 180 492 140 462 Q 120 360 160 266 Z", GL,
          [(GLS, "M 240 330 Q 316 360 312 420 Q 300 480 240 484 Q 200 488 170 476 Q 262 458 270 400 Q 270 356 240 330 Z")], width=2.4)
    for spine in (((200, 296, 32), (140, 290, 34), (102, 296, 30)), ((206, 354, 34), (130, 350, 36), (84, 352, 32)),
                  ((204, 410, 34), (140, 410, 34), (92, 408, 28)), ((206, 460, 30), (160, 464, 29), (124, 460, 24))):
        tube(list(spine), GL, GLS, side=-1, width=2.2)
    line("M 232 332 Q 262 372 248 428", 2.0)


# ── running ──────────────────────────────────────────────────────────────
HIP = (190, 318)
STRIDE = (  # (knee, ankle, shoe turn) for the near leg, one entry per frame; the far leg is two frames behind
    ((124, 356), (88, 406), -8), ((166, 380), (170, 416), 0), ((250, 362), (304, 378), 60), ((146, 350), (224, 364), 40))


def leg(knee, ankle, turn, far):
    k.frame()
    tube([(HIP[0] + (10 if far else -6), HIP[1] - 6, 11), (knee[0], knee[1], 9), (ankle[0], ankle[1], 11)], BLS if far else BL, BLS, None if far else BLH, width=2.2)
    at = (D[0] + 370 / D[2], D[1] + 262 / D[2])                         # ankle point of the drawn shoe
    shift = (ankle[0] - at[0], ankle[1] - at[1])
    shoe(D, at, shift, turn)
    sock(D, at, (shift[0] - 2, shift[1] - 6), turn)


def trailing_arm(hand, far):
    k.frame()
    shoulder = (206, 252) if far else (186, 268)
    mid = ((shoulder[0] + hand[0]) / 2 + 4, (shoulder[1] + hand[1]) / 2 + 12)
    tube([(*shoulder, 9), (*mid, 8), (*hand, 10)], SKS if far else SK, SKS, None if far else SKH, width=2.2)
    x, y = hand
    inked(f"M {x - 6} {y - 18} Q {x + 20} {y - 28} {x + 38} {y - 8} Q {x + 46} {y + 14} {x + 24} {y + 24} Q {x + 2} {y + 30} {x - 10} {y + 10} Q {x - 16} {y - 8} {x - 6} {y - 18} Z",
          GL, [(GLS, f"M {x - 10} {y + 10} Q {x + 14} {y + 18} {x + 46} {y + 4} Q {x + 46} {y + 24} {x + 24} {y + 24} Q {x + 2} {y + 30} {x - 10} {y + 10} Z")], width=2.2)
    for i in range(3):
        line(f"M {x + 40 - i * 3} {y - 8 + i * 10} Q {x + 26} {y - 12 + i * 10} {x + 18} {y - 4 + i * 10}", 2.0)
    tube([(x - 8, y - 10, 9), (x - 12, y + 6, 9)], GL, GLS, width=2.0)


# ── the spin ball ────────────────────────────────────────────────────────
def ball(turn):
    k.frame()
    cx, cy, r = 200, 372, 84

    def p(angle, radius):
        a = math.radians(angle + turn)
        return f"{cx + radius * math.cos(a):.1f} {cy + radius * math.sin(a):.1f}"

    for i in range(5):                                                   # quills flung round the ball
        a = i * 72
        inked(f"M {p(a, r * 0.96)} Q {p(a + 34, r * 1.14)} {p(a + 66, r * 1.34)} Q {p(a + 64, r * 1.04)} {p(a + 74, r * 0.94)} Z", BL, width=2.4)
    k.oval(cx, cy, r, r, BL, K, 2.4)
    for i in range(3):
        a = i * 120
        inked(f"M {p(a, 30)} Q {p(a + 50, 96)} {p(a + 128, 94)} Q {p(a + 74, 66)} {p(a + 58, 24)} Z", BLH if i else (150, 196, 255), width=0)
        line(f"M {p(a + 60, 40)} Q {p(a + 96, 88)} {p(a + 170, 98)}", 3.4, BLS)
    inked(f"M {p(190, r * 0.5)} Q {p(224, r * 0.86)} {p(268, r * 0.62)} Q {p(232, r * 0.5)} {p(190, r * 0.5)} Z", SK, width=0)
    k.oval(cx - 4, cy - 4, 20, 20, BLS)


if POSE.startswith("spin"):
    ball(int(POSE[4]) * 24)
elif POSE.startswith("run"):
    i = int(POSE[3])
    bob = 8 if i % 2 else 0
    swing = (0, 8, 0, -8)[i]
    trailing_arm((300, 236 - swing), True)
    leg(*STRIDE[(i + 2) % 4], True)
    k.move(-6, (190, 300), (-10, bob + 6))
    saved = k.turn

    def placed(part):
        """Draw a part leaning into the run."""
        original = k.move
        k.move = lambda *a, **kw: None
        k.turn = saved
        part()
        k.move = original
        k.move()

    placed(torso)
    placed(head)
    leg(*STRIDE[i], False)
    trailing_arm((312, 300 + swing), False)
elif POSE == "head":
    torso()
    head()
else:
    standing_legs(13.0 if POSE == "tap" else 0.0)
    torso()
    if POSE == "point":
        thumbs_up()
    head()
    hip_arm()

k.frame()
k.save("sonic_new")
