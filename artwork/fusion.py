"""The fusion dance: Goten, Trunks and the Gotenks they become.

Gotenks follows the arms-crossed artwork (400 px wide copy, 700 tall); the two boys share his face and
proportions and are posed for the four beats of the dance.  Every dancer is drawn as the one on the LEFT,
facing his partner on the right; the app mirrors the other.  CHAR: goten, trunks, gotenks, gotenks_ssj.
POSE: stand, ready, swing, sion, ha (boys) or crossed (Gotenks).
"""
import ink
from ink import WHITE, Drawing

CHAR, POSE = "gotenks", "crossed"
globals().update(ink.OVERRIDES)

K = (14, 10, 10)
SK, SKS, SKD = (248, 218, 168), (232, 190, 122), (208, 154, 96)
BLACK, GLINT = (12, 10, 12), (118, 114, 104)
LAV, LAVS = (123, 100, 168), (66, 52, 128)
SILVER, SILVERS, SILVERH = (196, 180, 226), (138, 118, 184), (232, 222, 250)
GOLD, GOLDS, GOLDH = (250, 205, 38), (200, 146, 20), (255, 242, 150)
TEAL, TEALS = (94, 168, 198), (12, 70, 100)
PANT, PANTS = (252, 251, 247), (176, 176, 176)
BOOT = (30, 24, 20)

k = Drawing(760, 710, out=1, ss=3)
k.origin = (200, 0)                                  # arms reach well past the 400 px of the artwork
H, T, L = (50, 0, 2.6), (50, 220, 2.6), (20, 370, 2.2)


def inked(d, fill, shades=(), width=1.9):
    k.shape(d, fill, shades, width=width, line=K)


def line(d, width=1.5, colour=K):
    k.stroke(d, width, colour)


def limb(spine, fill, shade, width=2.0, side=1):
    k.finger(spine, fill, shade, side=side, width=width, line=K)


# ── faces ────────────────────────────────────────────────────────────────
def face(iris, brow, brow_colour=BLACK, grin=False):
    k.frame(*H)
    for ear, fold in (("M 200 510 Q 150 468 128 500 Q 118 556 156 590 Q 186 616 214 590 Z", "M 188 520 Q 148 508 152 548 Q 160 574 188 578"),
                      ("M 452 510 Q 502 466 540 484 Q 546 548 506 592 Q 476 622 446 598 Z", "M 466 520 Q 508 496 514 536 Q 506 574 474 582")):
        inked(ear, SK, width=2.0)
        line(fold, 1.4)
    skull = "M 178 480 Q 200 380 330 372 Q 460 380 486 470 Q 492 520 468 576 Q 440 636 384 668 Q 348 690 316 688 Q 262 674 222 626 Q 184 570 178 480 Z"
    inked(skull, SK, [(SKS, "M 486 470 Q 492 520 468 576 Q 440 636 384 668 Q 348 690 316 688 Q 380 660 428 606 Q 470 552 486 470 Z")], width=2.2)
    for white, cx in (("M 216 512 Q 266 516 312 558 Q 306 580 292 584 Q 240 582 224 560 Q 216 538 216 512 Z", 276),
                      ("M 432 510 Q 386 516 350 556 Q 354 576 370 580 Q 416 578 430 558 Q 438 536 432 510 Z", 384)):
        inked(white, WHITE, width=1.6)
        k.oval(cx, 546, 17, 22, iris, K, 1.2)
        k.oval(cx, 546, 7, 11, BLACK)
        k.oval(cx - 5, 536, 4, 5, WHITE)
    for d in brow:
        inked(d, brow_colour, width=1.4)
    line("M 322 590 Q 316 612 318 624 L 338 622", 1.6)
    if grin:
        inked("M 298 650 Q 330 660 366 648 Q 352 678 330 678 Q 306 674 298 650 Z", (122, 38, 34), [(WHITE, "M 298 650 Q 330 660 366 648 L 362 658 Q 330 668 302 658 Z")], width=1.6)
    else:
        line("M 300 652 Q 334 664 364 648", 2.0)
        line("M 318 684 L 342 680", 1.3)
    line("M 236 600 L 268 596", 1.0, SKD)
    line("M 392 596 L 424 598", 1.0, SKD)


FIERCE = ("M 196 500 L 222 474 Q 280 498 326 546 L 316 566 Q 260 516 196 500 Z", "M 458 494 L 434 468 Q 384 494 338 546 L 348 566 Q 400 512 458 494 Z")
KID = ("M 212 490 L 232 478 Q 270 500 312 532 L 306 546 Q 262 512 212 490 Z", "M 436 488 L 418 476 Q 380 498 350 532 L 356 546 Q 394 510 436 488 Z")


def gotenks_hair(top, tops, glint, side, sides):
    k.frame(*H)
    inked("M 238 452 Q 150 330 118 162 L 164 250 L 202 118 L 232 262 Q 240 200 296 122 L 300 330 Q 300 420 238 452 Z", side,
          [(sides, "M 118 162 L 164 250 L 160 300 Q 130 240 118 162 Z"), (sides, "M 202 118 L 232 262 L 216 280 Q 200 200 202 118 Z")], width=2.0)
    inked("M 440 452 Q 520 380 624 430 Q 570 450 540 520 Q 566 500 588 502 Q 530 520 500 500 Q 470 520 448 492 Z", side, [(sides, "M 624 430 Q 570 450 540 520 L 530 480 Z")])
    inked("M 450 300 L 600 180 L 568 300 L 628 262 Q 600 400 500 478 Q 440 470 440 400 Z", side, [(sides, "M 600 180 L 568 300 L 540 330 Z"), (sides, "M 628 262 Q 600 400 500 478 Q 580 380 628 262 Z")])
    inked("M 58 300 Q 120 340 150 400 L 86 440 Q 140 458 190 500 L 232 480 L 250 380 Q 160 380 58 300 Z", side, [(sides, "M 58 300 Q 120 340 150 400 L 120 392 Z")])
    inked("M 186 478 Q 176 392 190 300 Q 220 190 300 100 L 336 104 L 360 6 L 392 98 Q 420 50 446 20 L 470 190 Q 500 130 546 100 Q 520 190 526 262 "
          "Q 532 330 500 420 Q 484 470 484 478 Q 462 410 420 392 Q 372 400 328 466 Q 296 400 232 394 Q 198 420 186 478 Z", top,
          [(tops, "M 484 478 Q 462 410 420 392 Q 372 400 328 466 Q 360 380 430 366 Q 490 380 500 420 Z")], width=2.2)
    for d in ("M 296 190 Q 262 250 292 318 Q 304 250 296 190 Z", "M 436 90 Q 420 140 458 190 Q 456 130 436 90 Z", "M 432 224 Q 442 290 396 354 Q 440 320 436 262 Z"):
        inked(d, glint, width=0)


def goten_hair():
    k.frame(*H)
    inked("M 200 486 Q 130 490 62 468 Q 120 450 140 420 Q 80 400 40 330 Q 110 356 160 342 Q 118 290 112 200 Q 176 262 228 262 Q 214 190 236 112 "
          "Q 270 180 320 196 Q 336 110 410 44 Q 400 130 424 180 Q 470 130 560 120 Q 514 180 506 232 Q 560 220 636 262 Q 570 290 548 332 "
          "Q 600 360 622 430 Q 560 412 520 420 Q 546 456 560 506 Q 506 480 478 486 Q 470 430 430 396 Q 420 440 402 470 Q 380 420 356 398 "
          "Q 336 440 300 478 Q 300 420 270 394 Q 226 420 200 486 Z", BLACK, width=2.0)
    for d in ("M 170 290 Q 220 330 300 330 Q 230 346 176 318 Z", "M 400 120 Q 392 200 420 250 Q 380 210 400 120 Z", "M 470 290 Q 540 300 576 330 Q 520 320 480 330 Z"):
        inked(d, (74, 76, 96), width=0)


def trunks_hair():
    k.frame(*H)
    inked("M 172 560 Q 122 520 128 420 Q 140 270 330 250 Q 520 262 540 420 Q 548 520 498 566 Q 496 500 470 470 Q 452 520 430 534 Q 434 440 392 394 "
          "Q 360 372 340 344 Q 322 386 286 410 Q 236 450 232 536 Q 208 514 200 474 Q 176 510 172 560 Z", SILVER,
          [(SILVERS, "M 540 420 Q 548 520 498 566 Q 496 500 470 470 Q 500 440 504 380 Q 530 390 540 420 Z"),
           (SILVERS, "M 172 560 Q 122 520 128 420 Q 150 470 176 484 Z"), (SILVERH, "M 190 340 Q 250 270 330 270 Q 270 296 220 370 Z")], width=2.2)
    line("M 340 262 Q 334 300 340 344", 1.6)
    line("M 280 290 Q 220 340 210 420", 1.4, SILVERS)
    line("M 400 292 Q 462 340 468 430", 1.4, SILVERS)


# ── Gotenks, arms crossed ────────────────────────────────────────────────
def gotenks(super_saiyan):
    k.frame(*L)
    for shoe, shine in (("M 146 600 Q 200 604 228 636 Q 232 664 196 686 Q 120 724 52 720 Q 34 714 48 692 Q 82 640 146 600 Z", "M 72 706 L 118 668 L 128 676 Z"),
                        ("M 430 606 Q 480 590 516 604 Q 566 662 614 708 Q 618 724 584 722 Q 490 716 440 686 Q 416 656 430 606 Z", "M 556 672 L 604 704 L 590 712 Z")):
        inked(shoe, BOOT, width=2.0)
        inked(shine, (214, 200, 214), width=0)
    for wrap, folds in (("M 156 498 Q 196 518 240 504 Q 228 560 236 606 Q 190 620 144 602 Q 160 550 156 498 Z", ("M 156 530 Q 196 552 232 536", "M 154 566 Q 190 586 230 574")),
                        ("M 404 504 Q 450 520 500 498 Q 504 550 516 604 Q 470 628 428 610 Q 424 556 404 504 Z", ("M 414 540 Q 460 556 502 534", "M 424 576 Q 468 594 508 572"))):
        inked(wrap, TEAL, width=2.0)
        for f in folds:
            line(f, 1.4, TEALS)
    pants = ("M 202 30 Q 330 44 452 28 Q 500 100 500 190 Q 506 250 496 320 Q 568 360 564 420 Q 566 470 524 498 Q 470 530 420 500 Q 380 520 360 470 "
             "Q 332 400 320 350 Q 300 420 262 440 Q 250 500 200 514 Q 130 520 96 460 Q 70 420 82 370 Q 110 330 140 320 Q 160 200 180 120 Z")
    inked(pants, PANT, [(PANTS, "M 330 60 Q 338 180 330 280 Q 380 350 420 500 Q 380 520 360 470 Q 332 400 320 350 Q 300 420 262 440 Q 320 330 316 250 Z"),
                        (PANTS, "M 452 28 Q 500 100 500 190 Q 506 250 496 320 Q 470 220 440 160 Z"), (PANTS, "M 96 460 Q 150 480 200 466 Q 240 455 262 440 Q 250 500 200 514 Q 130 520 96 460 Z"),
                        (PANTS, "M 420 440 Q 480 470 540 440 Q 560 430 564 420 Q 566 470 524 498 Q 470 530 420 500 Z")], width=2.2)
    for f in ("M 332 40 Q 340 160 328 276", "M 140 320 Q 170 380 240 410", "M 496 320 Q 460 380 400 400", "M 180 120 Q 200 230 168 300"):
        line(f, 1.5)
    k.frame(*T)
    inked("M 150 300 Q 330 330 516 300 Q 522 340 516 372 L 150 372 Z", (40, 24, 88), width=2.0)
    inked("M 190 160 Q 330 120 476 170 Q 470 300 446 400 L 218 400 Q 190 290 190 160 Z", SK, [(SKS, "M 190 160 Q 250 250 330 240 Q 400 250 476 170 Q 470 250 446 300 L 218 300 Z")], width=2.0)
    line("M 328 170 Q 322 240 330 300", 1.6)
    line("M 252 118 Q 300 140 322 170 Q 346 140 396 112", 1.8)
    for vest, deep in (("M 168 78 Q 230 40 262 92 Q 236 120 246 172 Q 226 220 210 300 Q 150 300 108 262 Q 40 230 44 160 Q 48 100 120 96 Q 130 80 168 78 Z",
                        "M 168 78 Q 230 40 262 92 Q 236 120 246 172 Q 200 120 168 78 Z"),
                       ("M 470 66 Q 420 44 398 100 Q 430 130 420 178 Q 440 230 448 300 Q 520 290 548 250 Q 596 230 592 160 Q 590 90 520 90 Q 500 70 470 66 Z",
                        "M 470 66 Q 420 44 398 100 Q 430 130 420 178 Q 450 120 470 66 Z")):
        inked(vest, GOLD, [(GOLDS, deep), (GOLDS, "M 108 262 Q 40 230 44 160 Q 90 230 210 300 Q 150 300 108 262 Z"), (GOLDS, "M 548 250 Q 596 230 592 160 Q 560 230 448 300 Q 520 290 548 250 Z")], width=2.2)
    inked("M 214 340 Q 330 360 446 340 Q 454 390 450 424 Q 330 444 214 428 Q 200 390 214 340 Z", TEAL, [(TEALS, "M 214 410 Q 330 424 450 396 L 450 424 Q 330 444 214 428 Z")], width=2.0)
    inked("M 190 392 Q 220 400 214 440 Q 140 520 140 640 Q 134 700 140 790 Q 90 770 60 800 Q 30 770 -2 750 Q 40 700 60 620 Q 80 520 150 440 Q 146 404 190 392 Z", TEAL,
          [(TEALS, "M 214 440 Q 140 520 140 640 Q 134 700 140 790 Q 110 778 92 776 Q 90 660 120 560 Q 150 480 214 440 Z")], width=2.0)
    # the crossed arms
    for upper, shade in (("M 78 168 Q 130 130 168 190 Q 190 240 214 262 Q 250 300 200 340 Q 160 360 130 300 Q 84 250 78 168 Z", "M 130 300 Q 160 330 214 300 Q 220 330 200 340 Q 160 360 130 300 Z"),
                         ("M 576 168 Q 524 130 486 196 Q 462 250 430 270 Q 396 310 440 352 Q 486 370 520 306 Q 568 250 576 168 Z", "M 520 306 Q 486 340 440 322 Q 430 340 440 352 Q 486 370 520 306 Z")):
        inked(upper, SK, [(SKS, shade)], width=2.2)
    inked("M 424 300 Q 480 330 440 390 Q 380 400 300 350 Q 280 320 300 290 Q 340 250 424 300 Z", SK, [(SKS, "M 440 390 Q 380 400 300 350 L 316 334 Q 380 372 448 362 Z")], width=2.2)
    inked("M 322 292 Q 430 280 434 300 L 420 372 Q 408 392 390 382 Q 330 346 308 320 Z", BOOT, width=2.2)
    inked("M 330 330 L 396 360 L 392 372 L 326 342 Z", (194, 186, 176), width=0)
    inked("M 130 232 Q 160 200 196 262 Q 280 250 340 282 Q 360 330 300 350 Q 230 396 188 380 Q 130 350 122 290 Q 118 250 130 232 Z", SK,
          [(SKS, "M 122 290 Q 160 360 240 370 Q 300 340 340 310 Q 360 330 300 350 Q 230 396 188 380 Q 130 350 122 290 Z")], width=2.2)
    line("M 196 262 Q 170 300 190 340", 1.6)
    inked("M 250 242 Q 330 196 374 210 Q 386 260 380 306 Q 340 316 296 342 Q 260 300 250 242 Z", BOOT, width=2.2)
    inked("M 308 296 L 368 262 L 376 276 L 316 310 Z", (194, 186, 176), width=0)
    face(BLACK, FIERCE)
    if super_saiyan:
        gotenks_hair(GOLD, GOLDS, GOLDH, GOLD, GOLDS)
    else:
        gotenks_hair(BLACK, (40, 36, 46), GLINT, LAV, LAVS)


# ── the two boys, posed ──────────────────────────────────────────────────
KIT = {
    "goten":  dict(top=(236, 110, 24), tops=(176, 66, 12), under=(28, 40, 108), sash=(32, 52, 148), sleeve=(28, 40, 108), band=(28, 52, 150), boot=(34, 50, 140), boots=(18, 26, 88)),
    "trunks": dict(top=(28, 92, 80), tops=(14, 56, 50), under=(26, 26, 34), sash=(236, 112, 26), sleeve=SK, band=(246, 184, 32), boot=(232, 156, 30), boots=(164, 96, 12)),
}
# each pose: body drop, lean, (knee, foot) for the back and front legs, (shoulder, elbow, hand) for the back and front arms
POSES = {
    "stand": (0, 0, ((128, 556), (112, 668)), ((222, 556), (238, 668)), ((122, 292), (88, 360), (100, 430)), ((228, 292), (262, 360), (250, 430))),
    "ready": (6, -4, ((118, 556), (92, 668)), ((230, 560), (252, 668)), ((228, 292), (140, 330), (30, 296)), ((122, 292), (30, 292), (-70, 286))),
    "swing": (46, 0, ((80, 566), (96, 668)), ((276, 566), (262, 668)), ((122, 292), (46, 268), (112, 190)), ((228, 292), (300, 250), (196, 178))),
    "sion":  (18, 3, ((108, 560), (84, 668)), ((248, 556), (268, 668)), ((122, 292), (198, 340), (312, 318)), ((228, 292), (318, 288), (418, 296))),
    "ha":    (52, 25, ((20, 596), (-76, 668)), ((286, 556), (292, 668)), ((122, 292), (62, 150), (196, 84)), ((228, 292), (346, 214), (356, 96))),
}


def boot(foot, kit, toe):
    x, y = foot

    def at(dx, dy):
        return f"{x + dx * toe} {y + dy}"

    inked(f"M {at(-30, -48)} Q {at(0, -58)} {at(28, -46)} L {at(30, -8)} Q {at(62, 0)} {at(70, 18)} Q {at(72, 30)} {at(46, 31)} L {at(-30, 30)} Q {at(-40, 6)} {at(-30, -48)} Z",
          kit["boot"], [(kit["boots"], f"M {x - 90} {y + 12} L {x + 90} {y + 12} L {x + 90} {y + 40} L {x - 90} {y + 40} Z")], width=2.4)
    line(f"M {at(-24, -24)} Q {at(0, -16)} {at(24, -25)}", 3.0, (236, 224, 190))


def hand(at, toward, kit, point):
    x, y = at
    dx, dy = at[0] - toward[0], at[1] - toward[1]
    n = max(1.0, (dx * dx + dy * dy) ** 0.5)
    dx, dy = dx / n, dy / n
    limb([(x - dx * 20, y - dy * 20, 17), (x - dx * 2, y - dy * 2, 18)], kit["band"], tuple(v * 2 // 3 for v in kit["band"]), width=2.2)
    limb([(x + dx * 6, y + dy * 6, 18), (x + dx * 24, y + dy * 24, 21), (x + dx * 36, y + dy * 36, 15)], SK, SKS, width=2.2)
    if point:                                        # index fingers meet in the last beat
        limb([(x + dx * 32 - dy * 8, y + dy * 32 + dx * 8, 8), (x + dx * 66 - dy * 9, y + dy * 66 + dx * 9, 7)], SK, SKS, width=2.0)


def arm(points, kit, point=False):
    shoulder, elbow, at = points
    limb([(*shoulder, 21), ((shoulder[0] + elbow[0]) / 2, (shoulder[1] + elbow[1]) / 2, 19), (*elbow, 16)], kit["sleeve"], SKS if kit["sleeve"] == SK else (14, 20, 62), width=2.4)
    limb([(*elbow, 17), ((elbow[0] + at[0]) / 2, (elbow[1] + at[1]) / 2, 17), (*at, 12)], SK, SKS, width=2.4)
    hand(at, elbow, kit, point)


def boy(name, pose):
    kit = KIT[name]
    drop, lean, back_leg, front_leg, back_arm, front_arm = POSES[pose]
    hip = (175, 438 + drop)
    k.frame()
    for (knee, foot), start, toe in ((back_leg, (148, hip[1]), -1), (front_leg, (204, hip[1]), 1)):
        limb([(*start, 40), (knee[0], knee[1] + drop * 0.35, 43), (foot[0], foot[1] - 44, 24)], kit["top"], kit["tops"], width=2.4, side=toe)
        boot(foot, kit, toe)

    def upper():
        """Chest, arms and head, leaning toward the partner."""
        k.frame()
        arm(back_arm, kit)
        k.frame()
        inked("M 126 270 Q 175 246 224 270 Q 238 300 224 340 L 214 424 Q 175 446 136 424 L 126 340 Q 112 300 126 270 Z", kit["top"],
              [(kit["tops"], "M 214 280 Q 238 300 224 340 L 214 424 Q 196 436 184 438 Q 214 380 214 280 Z")], width=2.4)
        inked("M 146 258 Q 175 250 204 258 L 190 322 Q 175 340 160 322 Z", kit["under"], width=2.0)
        inked("M 160 258 Q 175 254 190 258 L 184 288 Q 175 298 166 288 Z", SK, width=1.6)
        inked("M 134 406 Q 175 420 216 406 L 220 444 Q 175 462 130 444 Z", kit["sash"], width=2.2)
        inked("M 140 436 Q 166 436 168 448 Q 158 490 162 526 L 142 512 L 122 530 Q 126 480 140 436 Z", kit["sash"],
              [(tuple(v * 2 // 3 for v in kit["sash"]), "M 154 440 L 168 448 Q 158 490 162 526 L 148 516 Q 148 478 154 440 Z")], width=2.0)
        inked("M 150 230 Q 175 246 200 230 L 202 262 Q 175 276 148 262 Z", SKS, width=1.6)
        face(BLACK if name == "goten" else (38, 70, 140), KID, BLACK if name == "goten" else SILVERS, grin=pose in ("swing", "ha"))
        (goten_hair if name == "goten" else trunks_hair)()
        k.frame()
        arm(front_arm, kit, point=pose == "ha")

    k.move(lean, (175, 430), (lean * 1.4, drop))
    held = k.move
    k.move = lambda *a, **kw: None
    upper()
    k.move = held
    k.move()


if CHAR.startswith("gotenks"):
    gotenks(CHAR.endswith("ssj"))
else:
    boy(CHAR, POSE)
k.frame()
k.save(f"fusion_{CHAR}_{POSE}")
