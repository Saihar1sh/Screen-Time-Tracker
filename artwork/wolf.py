"""Wolf (Sekiro): his ready stance, the drawn katana raised across his body, the prosthetic hand on his hip.

Follows the game's official full-body artwork (1181 x 1699), turned into flat cel shading.  He faces the viewer;
the blade runs from his raised right hand down to his left hip.  POSE picks the drawing; only "ready" so far.
"""
import ink
from ink import LINE, Drawing

JACKET, JACKETS, JACKETH = (150, 84, 62), (100, 52, 40), (190, 122, 92)
UNDER, UNDERS = (112, 108, 100), (76, 72, 68)
PANT, PANTS, PANTH = (98, 100, 84), (64, 64, 54), (134, 136, 116)
SCARF, SCARFS, SCARFH = (214, 204, 184), (160, 148, 128), (238, 232, 218)
SASH, SASHS, CORD = (220, 212, 192), (168, 158, 138), (70, 96, 170)
WRAPD, WRAPDH = (54, 50, 48), (96, 90, 84)
BAND, ROPE, STRAW = (74, 84, 168), (172, 50, 48), (196, 170, 110)
METAL, METALS, METALH, WOOD = (124, 122, 116), (70, 68, 66), (186, 182, 172), (142, 102, 62)
SK, SKS, SKH = (226, 186, 150), (172, 124, 94), (244, 214, 186)
HAIR, HAIRH = (26, 22, 24), (74, 68, 70)
BLADE, BLADEH, STEEL = (126, 38, 42), (204, 100, 100), (206, 210, 218)
HILT, HILTW = (30, 24, 28), (150, 42, 42)
SHEATH, SHEATHH = (60, 32, 28), (112, 62, 52)
POSE = "ready"
globals().update(ink.OVERRIDES)

LW = 3.0


def heavier(k):
    line = k._line
    k._line = lambda pts, width, colour, taper=False: line(pts, width * LW, colour, taper)


def ready():
    k = Drawing(1181, 1699)
    heavier(k)
    top, right, legs = (0, 40, 0.9333), (560, 40, 0.9333), (130, 780, 0.9333)     # the three 1.4x views traced from

    # ── behind him: the scabbards ──────────────────────────────────────────
    k.frame(*top)
    k.shape(k.tube([(640, 620, 16), (800, 800, 15), (1040, 1150, 14)]), SHEATH,
            [(SHEATHH, k.tube([(640, 620, 16), (800, 800, 15), (1040, 1150, 14)], -0.5, 0.35))], width=1.0)
    k.frame(*legs)
    k.shape(k.tube([(560, 120, 15), (640, 300, 15), (690, 510, 14)]), (34, 30, 32),
            [((84, 80, 84), k.tube([(560, 120, 15), (640, 300, 15), (690, 510, 14)], -0.5, 0.3))], width=1.0)
    for y in (300, 420, 500):
        k.shape(k.tube([(640 + (y - 300) * 0.24, y - 8, 17), (642 + (y - 300) * 0.24, y + 8, 17)]), METAL, width=0.7)

    # ── legs ───────────────────────────────────────────────────────────────
    k.shape("M 200 110 Q 300 100 420 110 Q 470 250 450 400 Q 400 420 320 420 Q 250 410 210 400 Q 190 260 200 110 Z", PANT,
            [(PANTS, "M 200 110 Q 190 260 210 400 Q 240 408 270 410 Q 230 280 240 110 Z"),
             (PANTH, "M 340 120 Q 380 240 370 380 Q 350 260 320 130 Z")], width=1.0)
    k.shape("M 420 110 Q 520 100 640 120 Q 660 260 630 410 Q 580 420 520 416 Q 470 330 450 230 Z", PANT,
            [(PANTS, "M 560 120 Q 640 130 646 200 Q 640 320 626 410 Q 600 300 560 120 Z"),
             (PANTH, "M 470 140 Q 500 250 520 360 Q 480 280 466 170 Z")], width=1.0)
    for d in ("M 260 160 Q 290 260 280 380", "M 400 150 Q 420 260 410 390", "M 500 150 Q 530 260 540 400", "M 600 160 Q 610 280 600 400"):
        k.stroke(d, 0.7)
    for x0, x1 in ((222, 348), (512, 640)):                          # the shins: wraps, blue band, red rope
        k.shape(f"M {x0 + 4} 420 L {x1 - 6} 420 Q {x1} 560 {x1 - 16} 690 L {x0 + 18} 690 Q {x0} 560 {x0 + 4} 420 Z", WRAPD,
                [(WRAPDH, f"M {x0 + 12} 440 L {x0 + 40} 440 Q {x0 + 30} 560 {x0 + 34} 680 L {x0 + 22} 680 Q {x0 + 8} 560 {x0 + 12} 440 Z")], width=1.0)
        for y in (500, 550, 600, 645):
            k.stroke(f"M {x0 + 8} {y} L {x1 - 10} {y - 14}", 0.7, WRAPDH, taper=False)
        k.shape(f"M {x0} 400 L {x1} 404 L {x1} 424 L {x0} 420 Z", BAND, width=0.9)
        k.shape(f"M {x0 - 4} 436 Q {(x0 + x1) / 2} 428 {x1 + 4} 440 L {x1 + 2} 462 Q {(x0 + x1) / 2} 452 {x0 - 2} 460 Z", ROPE, width=0.9)
    k.shape("M 230 680 L 330 684 Q 340 720 330 740 Q 260 760 118 764 Q 106 752 128 738 Q 200 712 230 680 Z", WRAPD,
            [(WRAPDH, "M 150 740 Q 220 726 300 720 Q 230 740 160 748 Z")], width=1.0)
    k.stroke("M 130 750 Q 230 736 330 730", 1.0, STRAW, taper=False)
    k.stroke("M 200 726 L 260 696 L 300 724", 0.9, STRAW, taper=False)
    k.shape("M 600 680 L 650 678 Q 668 720 690 760 Q 690 784 660 788 L 620 788 Q 598 740 600 680 Z", WRAPD,
            [(WRAPDH, "M 610 690 L 630 690 Q 630 740 640 780 L 622 780 Q 608 740 610 690 Z")], width=1.0)
    k.stroke("M 604 730 L 664 724 M 606 760 L 682 756", 0.9, STRAW, taper=False)

    # the jacket's tattered skirt, swept to his right
    k.shape("M 130 0 Q 220 20 300 60 Q 300 200 250 300 L 236 270 L 226 320 L 210 280 L 200 310 L 188 250 Q 120 210 60 180 "
            "L 92 172 L 40 190 Q 90 120 130 0 Z", JACKET,
            [(JACKETS, "M 188 250 Q 120 210 60 180 L 92 172 L 40 190 Q 100 196 180 220 Z"), (JACKETH, "M 140 20 Q 200 40 250 70 Q 190 60 150 50 Z")], width=1.0)
    k.shape("M 420 0 Q 560 0 680 40 Q 700 160 690 250 L 672 230 L 664 270 L 640 240 L 626 290 L 600 250 L 580 300 L 556 260 "
            "L 520 300 Q 470 200 430 120 Z", JACKET,
            [(JACKETS, "M 600 20 Q 690 60 690 250 L 672 230 L 664 270 L 640 240 Q 660 120 600 20 Z"), (JACKETH, "M 440 20 Q 520 30 600 40 Q 520 46 450 50 Z")], width=1.0)

    # ── upper body ─────────────────────────────────────────────────────────
    k.frame(*top)
    k.shape("M 392 344 Q 560 296 730 336 Q 800 372 806 462 Q 804 600 790 762 L 760 786 L 740 770 L 712 800 L 690 780 L 650 804 "
            "Q 560 800 470 804 L 440 784 L 410 806 L 380 784 L 330 790 Q 326 600 356 440 Z", JACKET,
            [(JACKETS, "M 700 360 Q 790 400 798 500 Q 796 640 790 762 L 760 786 L 740 770 L 712 800 Q 744 600 700 360 Z"),
             (JACKETS, "M 356 440 Q 326 600 330 790 L 380 784 Q 380 620 400 440 Z"),
             (JACKETS, "M 640 420 Q 680 560 660 800 L 690 780 Q 700 600 680 430 Z"),
             (JACKETH, "M 420 350 Q 560 318 690 344 Q 560 344 430 372 Z"),
             (JACKETH, "M 730 350 Q 780 380 790 440 Q 770 400 726 380 Z")], width=1.0)
    for d in ("M 700 380 Q 740 560 730 760", "M 380 470 Q 360 620 370 770", "M 410 500 Q 400 620 420 760", "M 760 470 Q 770 600 760 740",
              "M 660 700 Q 690 740 700 790", "M 430 720 Q 450 760 440 800"):
        k.stroke(d, 0.7)
    k.shape("M 450 420 Q 540 400 640 420 Q 650 560 630 720 Q 540 740 460 720 Q 440 560 450 420 Z", UNDER,
            [(UNDERS, "M 580 420 Q 650 440 640 560 Q 630 680 626 720 Q 600 560 580 420 Z")], width=1.0)
    for d in ("M 500 450 Q 520 560 510 700", "M 560 450 Q 580 580 570 700", "M 440 460 Q 410 560 420 700", "M 690 440 Q 720 560 716 700"):
        k.stroke(d, 0.7)
    k.shape("M 450 620 Q 560 600 700 620 L 704 690 Q 570 706 446 690 Z", SASH,
            [(SASHS, "M 446 668 Q 570 684 704 668 L 704 690 Q 570 706 446 690 Z")], width=1.0)
    k.shape("M 476 640 Q 560 632 690 640 L 690 652 Q 560 646 476 652 Z", CORD, width=0.7)
    k.shape("M 520 636 Q 540 628 552 640 Q 548 660 532 664 Q 518 656 520 636 Z", CORD, width=0.7)
    k.shape("M 420 440 Q 440 460 448 486 Q 430 480 414 470 Z", CORD, width=0.7)

    # the scarf: wound round his neck, hanging at his chest, a strip flying out behind
    k.frame(*right)
    k.shape("M 70 300 Q 120 260 180 230 L 196 196 L 206 222 Q 250 250 290 266 Q 240 286 180 290 Q 130 300 90 320 Z", SCARF,
            [(SCARFS, "M 90 320 Q 130 300 180 290 Q 240 286 290 266 Q 230 300 170 306 Q 130 312 96 330 Z")], width=1.0)
    k.frame(*top)
    k.shape("M 430 300 Q 490 330 560 310 Q 620 290 650 320 Q 660 400 620 470 Q 560 500 500 480 Q 450 470 440 420 Q 420 360 430 300 Z", SCARF,
            [(SCARFS, "M 440 420 Q 450 470 500 480 Q 560 500 620 470 Q 630 440 640 420 Q 580 456 520 452 Q 470 446 440 420 Z"),
             (SCARFH, "M 450 320 Q 500 340 560 326 Q 500 352 456 344 Z")], width=1.0)
    for d in ("M 460 360 Q 520 386 600 370", "M 470 400 Q 540 420 620 400", "M 520 440 Q 560 470 600 450"):
        k.stroke(d, 0.7, SCARFS)

    # prosthetic arm to the hip, then its metal hand gripping the scabbard
    k.frame(*right)
    k.shape("M 150 360 Q 200 340 240 380 Q 270 440 300 500 Q 340 540 352 560 Q 340 600 300 610 Q 250 580 220 520 Q 180 460 160 420 Z", JACKET,
            [(JACKETS, "M 160 420 Q 180 460 220 520 Q 250 580 300 610 Q 250 600 210 560 Q 170 500 150 440 Z")], width=1.0)
    k.shape("M 180 400 Q 220 386 252 410 Q 300 470 340 520 Q 356 560 344 590 Q 310 600 286 580 Q 236 520 196 460 Q 176 430 180 400 Z", METAL,
            [(METALS, "M 196 460 Q 236 520 286 580 Q 310 600 344 590 Q 320 570 290 540 Q 250 490 210 430 Z"),
             (METALH, "M 200 404 Q 226 396 246 414 Q 222 410 206 418 Z")], width=1.1)
    for i in range(4):
        x, y = 205 + i * 30, 420 + i * 40
        k.shape(k.tube([(x - 14, y + 10, 6), (x + 22, y - 12, 6)]), METALS, width=0.7)
    k.stroke("M 280 520 Q 330 520 390 552", 0.9, STRAW)
    k.shape("M 236 580 Q 290 570 340 590 Q 352 620 330 646 Q 280 660 230 650 Q 214 620 236 580 Z", WOOD,
            [(METALS, "M 230 630 Q 280 646 334 630 L 330 646 Q 280 660 230 650 Z")], width=1.0)
    for f in range(4):
        k.finger([(236, 590 + f * 16, 7), (190, 596 + f * 16, 6), (150, 604 + f * 16, 5)], METAL, METALS, METALH, width=0.8)

    # the raised right arm: sleeve, wrapped forearm, the fist on the hilt
    k.frame(*top)
    k.shape("M 380 350 Q 330 360 300 400 Q 290 450 320 470 Q 360 460 400 440 Z", JACKET,
            [(JACKETS, "M 300 420 Q 296 456 320 470 Q 360 460 400 440 Q 350 450 310 430 Z")], width=1.0)
    k.shape("M 196 236 Q 240 230 262 250 Q 290 330 312 420 Q 300 450 270 452 Q 240 440 228 400 Q 210 320 196 236 Z", WRAPD,
            [(WRAPDH, "M 206 250 Q 226 330 240 410 Q 220 380 212 330 Q 204 290 206 250 Z")], width=1.0)
    for y in (280, 320, 360, 400):
        k.stroke(f"M {204 + (y - 240) * 0.2} {y} L {262 + (y - 240) * 0.25} {y - 10}", 0.8, WRAPDH, taper=False)
    k.shape("M 218 340 Q 250 334 284 346 L 288 360 Q 252 350 220 356 Z", ROPE, width=0.7)
    k.shape(k.tube([(78, 88, 10), (250, 228, 12)]), HILT, width=1.0)
    for i in range(6):
        x = 96 + i * 26
        k.stroke(f"M {x - 6} {100 + i * 21} L {x + 8} {88 + i * 21} M {x - 6} {88 + i * 21} L {x + 8} {100 + i * 21}", 0.7, HILTW, taper=False)
    k.shape("M 76 76 Q 92 78 96 96 Q 86 106 70 98 Q 64 84 76 76 Z", (120, 110, 100), width=0.8)
    k.shape("M 172 196 Q 196 166 230 172 Q 254 186 250 222 Q 240 250 206 252 Q 176 240 172 196 Z", SK,
            [(SKS, "M 172 210 Q 178 240 206 252 Q 240 250 250 222 Q 220 240 190 232 Z"), (SKH, "M 190 182 Q 212 174 234 180 Q 210 182 194 192 Z")], width=1.0)
    for s in ("M 190 196 Q 214 186 238 192", "M 186 212 Q 212 202 244 208"):
        k.stroke(s, 0.6)
    k.shape("M 240 230 L 272 204 L 320 232 L 300 270 L 262 276 L 236 256 Z", (40, 36, 34), [((110, 100, 90), "M 250 236 L 272 216 L 304 236 L 272 248 Z")], width=1.0)
    k.shape("M 286 238 Q 300 232 312 244 L 626 552 Q 620 568 608 572 L 284 256 Z", BLADE,
            [(BLADEH, "M 296 236 Q 304 236 312 244 L 626 552 L 618 556 Z"), (STEEL, "M 286 248 L 610 566 L 608 572 L 284 256 Z")], width=1.0)

    # head, from a 3.6x view whose corner is (400, 110): topknot, swept-back hair, face turned down to his right
    k.frame(378.8, 66.5, 2.087)                     # drawn 15% larger than traced, scaled about his chin
    k.shape("M 470 300 L 420 170 L 360 150 L 412 140 L 440 70 L 470 150 L 520 56 L 540 140 L 592 104 L 562 190 L 622 250 L 540 262 L 520 302 Z", HAIR,
            [(HAIRH, "M 440 70 L 470 150 L 452 160 Z"), (HAIRH, "M 520 56 L 540 140 L 524 146 Z")], width=0.5)
    k.shape("M 178 420 Q 158 330 222 262 Q 330 226 462 250 Q 512 320 520 400 Q 512 440 500 446 L 470 424 Q 400 392 320 374 Q 240 386 178 420 Z", HAIR,
            [(HAIRH, "M 230 280 Q 330 248 450 268 Q 330 262 240 300 Z"), (HAIRH, "M 200 360 Q 260 320 340 310 Q 260 336 210 380 Z")], width=0.5)
    for d in ("M 200 380 Q 300 300 470 300", "M 230 330 Q 330 280 480 330", "M 190 400 Q 280 350 400 350"):
        k.stroke(d, 0.25, HAIRH)
    k.shape("M 468 430 Q 500 410 512 440 Q 516 490 490 522 Q 474 522 466 500 Z", SK, [(SKS, "M 480 432 Q 504 440 506 480 Q 496 510 484 514 Q 496 470 480 432 Z")], width=0.45)
    k.stroke("M 482 452 Q 498 470 486 500", 0.25)
    k.shape("M 178 420 Q 172 470 184 500 Q 200 540 214 580 L 222 600 Q 238 612 244 618 Q 250 650 268 680 Q 300 700 340 696 Q 400 670 440 620 "
            "Q 470 580 478 540 Q 500 520 500 470 Q 490 430 470 420 Q 400 392 320 374 Q 240 386 178 420 Z", SK,
            [(SKS, "M 380 420 Q 450 430 478 470 Q 490 530 470 580 Q 440 630 400 664 Q 440 560 380 420 Z"),
             (SKS, "M 184 500 Q 230 490 280 500 Q 240 506 200 520 Z"), (SKS, "M 268 680 Q 300 700 340 696 Q 310 690 286 674 Z"),
             (SKH, "M 200 430 Q 260 400 330 396 Q 260 420 210 450 Z")], width=0.5)
    k.shape("M 184 492 Q 230 470 282 474 L 284 486 Q 232 486 188 504 Z", LINE, width=0.2)
    k.shape("M 306 476 Q 350 458 404 458 L 404 470 Q 352 472 308 488 Z", LINE, width=0.2)
    k.stroke("M 200 522 Q 228 530 262 522", 0.45)                     # eyes cast down
    k.stroke("M 310 516 Q 340 526 380 516", 0.45)
    k.stroke("M 252 522 Q 236 560 224 598 Q 236 606 250 602", 0.35)
    k.stroke("M 252 636 Q 290 630 330 640", 0.4)
    k.stroke("M 300 470 Q 320 520 346 566", 0.3, (150, 80, 70))       # the scar across his brow and cheek
    k.stroke("M 410 560 Q 430 600 420 640", 0.25, SKS)
    k.save("wolf_ready")


ready()
