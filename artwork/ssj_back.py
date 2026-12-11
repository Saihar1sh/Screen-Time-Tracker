"""Super Saiyan seen from behind, with the aura and the plain around him, following the 1st reference (400 x 500)."""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import ink
from ink import OUT_DIR, Drawing

HR, HRS, HRD, HRH = (250, 196, 40), (212, 142, 22), (158, 96, 16), (255, 240, 150)
SK, SKS, SKD, SKH = (232, 168, 118), (176, 100, 64), (124, 62, 44), (255, 226, 164)
NV, NVS, NVH = (24, 36, 52), (12, 18, 30), (58, 82, 104)
OR, ORS, ORD, ORH = (194, 90, 22), (134, 52, 14), (92, 32, 12), (250, 164, 42)
BT, BTH = (18, 32, 38), (62, 90, 92)
LINE = (46, 20, 8)

globals().update(ink.OVERRIDES)

k = Drawing(400, 500)

# ── legs ────────────────────────────────────────────────────────────────
pants = ("M 170 236 Q 201 242 232 236 Q 238 250 240 258 Q 246 288 254 320 Q 258 336 258 340 Q 262 356 264 366 Q 272 386 278 404 L 272 418 L 280 424 "
         "Q 278 434 272 438 Q 258 446 240 444 L 224 438 Q 222 426 222 420 L 215 414 Q 218 396 216 386 L 211 376 Q 210 366 210 358 Q 204 346 202 340 "
         "Q 200 326 200 316 Q 196 330 192 340 Q 196 354 194 364 Q 188 376 190 384 Q 194 398 191 410 Q 186 424 182 430 L 184 440 Q 166 449 146 448 "
         "L 132 440 L 122 428 L 130 414 L 124 404 Q 132 396 135 388 Q 138 378 136 370 Q 142 358 144 348 L 138 340 Q 148 330 152 320 "
         "Q 154 304 156 290 Q 160 272 164 260 Q 166 248 170 236 Z")
k.shape(pants, OR, [
    (ORS, "M 188 240 L 214 240 Q 212 268 216 292 Q 224 304 214 312 Q 206 300 201 316 Q 196 300 186 310 Q 178 300 188 290 Q 192 266 188 240 Z"),
    (ORS, "M 152 296 Q 170 308 196 312 Q 176 322 160 316 Z"), (ORS, "M 244 296 Q 228 310 204 312 Q 224 324 240 316 Z"),
    (ORS, "M 144 348 Q 160 354 178 372 Q 188 380 188 392 Q 168 378 150 372 Z"), (ORS, "M 258 352 Q 240 358 224 374 Q 214 382 216 394 Q 234 380 252 376 Z"),
    (ORS, "M 130 414 Q 154 404 172 410 Q 186 414 190 404 L 186 424 Q 164 434 140 424 Z"), (ORS, "M 272 418 Q 250 406 232 412 Q 218 416 216 400 L 222 422 Q 244 436 266 428 Z"),
    (ORD, "M 196 244 Q 206 270 200 316 Q 196 280 192 252 Z"), (ORD, "M 158 342 Q 176 350 186 366 Q 172 362 156 350 Z"), (ORD, "M 246 342 Q 228 350 218 366 Q 232 362 248 350 Z"),
    (ORD, "M 136 390 Q 160 398 180 428 Q 158 416 134 398 Z"), (ORD, "M 266 392 Q 244 400 226 428 Q 248 418 268 400 Z"),
    (ORH, "M 168 244 Q 160 272 154 296 Q 150 318 138 340 L 148 338 Q 160 316 164 292 Q 168 266 176 246 Z"),
    (ORH, "M 236 244 Q 244 270 250 300 Q 258 332 262 348 L 254 346 Q 244 318 240 294 Q 234 266 228 246 Z"),
    (ORH, "M 144 348 Q 140 372 124 404 L 134 402 Q 148 378 152 356 Z"), (ORH, "M 262 366 Q 270 388 278 404 L 268 402 Q 258 386 254 370 Z"),
    (ORH, "M 122 428 L 138 420 Q 150 430 146 448 L 132 440 Z"), (ORH, "M 280 424 L 264 420 Q 252 430 258 445 L 272 438 Z")], width=1.0, line=LINE)
for s in ("M 200 246 Q 208 280 200 314", "M 158 292 Q 172 308 194 312", "M 244 292 Q 230 308 206 312", "M 146 350 Q 166 358 184 382", "M 258 354 Q 238 362 220 386",
          "M 135 388 Q 160 396 178 424", "M 270 396 Q 246 402 228 430", "M 130 414 Q 156 408 188 420", "M 272 418 Q 248 410 218 420", "M 148 322 Q 160 332 176 334",
          "M 252 322 Q 240 334 224 336", "M 176 250 Q 174 270 164 282", "M 226 250 Q 230 270 240 282"):
    k.stroke(s, 1.2, ORD)
# tears in the cloth
for tear, flap in (("M 138 340 L 152 338 L 146 346 L 156 344 L 144 356 L 136 358 Z", "M 135 350 L 148 346 L 138 360 Z"),
                   ("M 246 328 L 262 334 L 256 338 L 264 344 L 250 342 Z", "M 252 340 L 263 346 L 256 350 Z")):
    k.shape(tear, SKS, width=0.8, line=LINE)
    k.shape(flap, ORH, width=0.8, line=LINE)

# ── boots, seen from behind ──────────────────────────────────────────────
k.shape("M 132 442 Q 152 450 173 445 Q 170 462 166 470 L 160 486 L 158 492 L 162 500 L 118 500 L 128 488 L 128 480 Q 129 460 132 442 Z", BT,
        [(BTH, "M 133 448 L 140 448 Q 134 466 136 484 L 129 482 Q 129 462 133 448 Z"), (BTH, "M 126 492 L 140 490 L 136 500 L 120 500 Z")], width=1.1, line=LINE)
k.shape("M 236 444 Q 255 449 274 442 Q 278 458 277 470 L 276 484 L 283 500 L 255 500 L 254 486 L 244 466 Q 238 454 236 444 Z", BT,
        [(BTH, "M 274 446 L 267 448 Q 274 466 270 484 L 276 482 Q 278 462 274 446 Z"), (BTH, "M 276 490 L 264 490 L 270 500 L 282 500 Z")], width=1.1, line=LINE)
for s in ("M 162 448 Q 162 464 156 482", "M 256 447 Q 262 464 266 482", "M 150 492 L 149 500", "M 266 492 L 268 500"):
    k.stroke(s, 2.6, (150, 40, 30), False)
for s in ("M 128 483 Q 144 491 160 486", "M 254 486 Q 266 490 277 483"):
    k.stroke(s, 3.0, (170, 132, 62), False)

# ── arms ────────────────────────────────────────────────────────────────
arm_l = ("M 164 156 Q 152 156 148 170 Q 146 180 148 190 Q 144 198 144 206 Q 145 212 143 218 Q 137 232 136 248 Q 134 256 135 262 L 155 266 "
         "Q 158 254 161 246 Q 167 232 167 224 Q 168 214 170 206 Q 176 194 176 182 Q 174 166 164 156 Z")
k.shape(arm_l, SK, [(SKS, "M 164 160 Q 176 170 176 184 Q 176 194 170 206 Q 168 216 167 224 Q 167 232 161 246 L 155 264 L 149 262 Q 150 246 156 234 Q 162 218 160 206 Q 168 194 166 180 Z"),
                    (SKD, "M 170 190 Q 168 202 162 208 Q 168 214 166 224 L 170 206 Z"),
                    (SKH, "M 156 158 Q 148 170 148 190 Q 144 200 143 218 Q 137 232 135 262 L 141 262 Q 141 238 147 222 Q 150 204 152 192 Q 150 172 160 160 Z")], width=1.0, line=LINE)
for s in ("M 150 182 Q 160 190 172 184", "M 156 164 Q 164 174 164 184", "M 148 206 Q 156 214 166 208", "M 160 218 Q 152 232 150 250", "M 153 176 Q 158 178 160 186"):
    k.stroke(s, 1.1, SKD)
arm_r = ("M 258 156 Q 268 160 272 174 Q 274 182 276 190 Q 280 204 280 220 Q 284 232 283 242 Q 283 254 280 263 L 261 262 Q 259 250 258 242 "
         "Q 262 232 262 224 Q 258 216 256 214 Q 248 202 249 196 Q 252 172 258 156 Z")
k.shape(arm_r, SK, [(SKS, "M 252 176 Q 248 192 249 198 Q 252 208 258 216 Q 264 224 262 232 Q 258 242 261 262 L 268 262 Q 266 244 270 234 Q 272 220 264 212 Q 256 198 260 178 Z"),
                    (SKH, "M 262 158 Q 274 174 276 190 Q 280 204 280 220 Q 284 234 283 242 L 280 263 L 275 262 Q 278 244 277 234 Q 274 214 272 202 Q 270 182 262 164 Z")], width=1.0, line=LINE)
for s in ("M 262 178 Q 270 196 266 210", "M 258 196 Q 264 204 272 202", "M 266 220 Q 276 232 274 252", "M 262 228 Q 268 236 268 250"):
    k.stroke(s, 1.1, SKD)
for band, light in (("M 133 261 Q 144 263 156 266 Q 155 276 152 285 Q 142 284 133 280 Q 132 270 133 261 Z", "M 134 262 L 141 264 Q 138 272 139 281 L 133 279 Z"),
                    ("M 260 262 Q 270 264 280 261 Q 281 272 279 278 Q 270 282 261 280 Q 259 270 260 262 Z", "M 279 262 L 273 264 Q 276 272 274 280 L 279 278 Z")):
    k.shape(band, NV, [(NVH, light)], width=1.0, line=LINE)
k.shape("M 134 282 Q 142 284 151 285 Q 154 292 153 298 Q 158 302 154 306 Q 148 311 141 309 Q 134 306 133 302 Q 131 292 134 282 Z", SK,
        [(SKH, "M 134 283 L 140 284 Q 136 296 140 307 L 133 301 Z"), (SKS, "M 146 286 Q 154 296 153 306 L 148 309 Q 148 296 144 288 Z")], width=1.0, line=LINE)
k.shape("M 262 280 Q 270 282 278 279 Q 279 290 274 300 Q 270 306 260 305 Q 252 303 251 298 Q 249 290 255 284 Z", SK,
        [(SKH, "M 276 280 L 270 282 Q 274 294 266 304 L 274 300 Q 279 290 276 280 Z"), (SKS, "M 252 292 Q 260 288 264 296 Q 262 304 256 303 Z")], width=1.0, line=LINE)
for s in ("M 136 299 Q 144 297 153 299", "M 138 304 Q 146 302 154 304", "M 253 292 Q 258 288 264 292", "M 254 298 Q 260 296 266 299", "M 262 284 Q 258 290 262 296"):
    k.stroke(s, 1.0, SKD)

# ── neck, side of the face, ear ──────────────────────────────────────────
k.shape("M 176 112 Q 190 106 222 108 Q 222 124 227 132 Q 232 138 242 143 Q 214 154 186 141 Q 194 134 192 132 Q 180 130 175 122 Q 172 116 176 112 Z", SK,
        [(SKS, "M 190 110 L 222 108 L 222 118 Q 208 124 196 118 Z"), (SKD, "M 190 116 Q 194 126 192 134 L 196 124 Z"), (SKS, "M 214 120 Q 220 132 214 144 Q 222 138 224 128 Z"),
         (SKH, "M 222 116 Q 224 134 242 143 L 234 144 Q 220 134 219 120 Z"), (SKH, "M 175 120 Q 180 130 190 132 L 183 132 Z")], width=1.0, line=LINE)
for s in ("M 194 122 Q 198 130 196 138", "M 212 130 Q 214 138 220 143", "M 204 142 Q 210 146 216 144"):
    k.stroke(s, 1.0, SKD)

for line, width in (("M 175 108 Q 180 110 184 108", 1.5), ("M 178 113 Q 181 114 183 112", 0.9), ("M 175 112 Q 172 118 176 120", 1.0),
                    ("M 178 125 Q 181 125 184 124", 1.0), ("M 190 112 Q 194 108 193 118", 1.0)):
    k.stroke(line, width, LINE)

# ── torn dark undershirt ────────────────────────────────────────────────
shirt = ("M 160 144 Q 170 138 186 138 Q 196 145 206 145 Q 220 145 230 141 L 242 138 Q 252 142 258 147 L 268 156 L 264 162 L 270 168 L 262 178 "
         "Q 254 190 248 196 Q 240 208 238 214 L 240 222 L 232 224 L 224 220 L 212 226 L 200 222 L 188 228 L 178 222 L 170 226 Q 170 214 172 206 "
         "Q 176 194 175 182 Q 174 170 168 164 L 156 156 L 146 162 L 150 156 L 143 154 L 152 149 Z")
k.shape(shirt, NV, [
    (NVS, "M 178 150 Q 196 170 232 162 Q 214 178 190 172 Z"), (NVS, "M 182 188 Q 206 200 236 186 Q 220 210 192 204 Z"), (NVS, "M 236 146 Q 250 170 240 200 Q 232 176 236 146 Z"),
    (NVH, "M 188 154 Q 206 158 226 152 Q 212 162 192 159 Z"), (NVH, "M 196 190 Q 212 190 230 180 Q 218 195 200 195 Z"), (NVH, "M 184 202 Q 190 214 204 218 Q 192 220 184 210 Z"),
    ((196, 150, 40), "M 266 154 L 270 168 L 262 178 L 246 200 L 248 190 L 260 174 L 262 160 Z")], width=1.1, line=LINE)
for s in ("M 168 150 Q 180 160 182 172", "M 250 148 Q 244 164 246 178", "M 180 176 Q 200 186 226 178", "M 174 196 Q 188 202 196 214", "M 234 190 Q 228 204 214 210"):
    k.stroke(s, 1.1, NVS)
# sash and the ragged remains of the gi round the waist
k.shape("M 170 228 Q 201 234 233 228 L 233 240 Q 201 246 170 240 Z", NV, [(NVH, "M 172 230 Q 200 236 231 230 L 230 233 Q 200 239 173 233 Z")], width=1.0, line=LINE)
k.shape("M 166 226 L 172 220 L 176 224 L 184 219 L 188 226 L 193 222 L 192 232 L 186 230 L 182 242 L 178 232 L 172 236 L 172 230 Z", OR, [(ORH, "M 168 225 L 184 221 L 176 228 Z")], width=0.9, line=LINE)
k.shape("M 208 222 L 214 218 L 220 224 L 228 219 L 234 222 L 244 219 L 238 225 L 242 230 L 232 230 L 228 236 L 222 229 L 214 231 L 212 226 Z", OR, [(ORH, "M 224 222 L 242 220 L 232 227 Z")], width=0.9, line=LINE)

# ── hair ────────────────────────────────────────────────────────────────
hair = ("M 143 57 Q 150 64 156 66 Q 158 54 163 45 Q 170 36 174 26 Q 178 34 177 44 Q 182 37 183 33 Q 190 27 197 20 Q 197 27 197 32 "
        "Q 208 22 215 7 Q 222 18 226 30 Q 230 44 229 54 Q 235 46 243.5 39 Q 242 52 240 62 Q 240 70 238 76 Q 244 76 251.5 73.5 Q 246 84 240 90 "
        "Q 234 98 228 101 Q 234 105 239 107 Q 232 110 227 109 Q 216 114 204 112 L 196 114 Q 190 106 184 100 Q 182 104 181 110 L 177 116 "
        "Q 174 108 172 104 Q 172 112 168 119 Q 162 114 159 106 Q 160 100 161 97 Q 152 94 148 86 Q 144 72 143 57 Z")
k.shape(hair, HR, [
    (HRS, "M 174 44 Q 184 62 182 84 Q 176 66 174 44 Z"), (HRS, "M 196 30 Q 200 52 190 72 Q 188 50 196 30 Z"), (HRS, "M 212 42 Q 220 62 212 84 Q 200 96 190 100 Q 204 76 208 58 Z"),
    (HRS, "M 224 70 Q 226 90 212 100 Q 200 108 192 106 Q 214 94 224 70 Z"), (HRS, "M 226 30 Q 230 50 224 68 Q 222 48 218 32 Z"), (HRS, "M 240 56 Q 238 76 226 92 Q 230 72 240 56 Z"),
    (HRS, "M 150 68 Q 154 84 166 94 Q 156 92 150 84 Z"), (HRD, "M 196 108 Q 214 104 228 100 Q 220 112 204 112 Z"), (HRD, "M 208 62 Q 212 76 202 88 Q 206 76 208 62 Z"),
    (HRD, "M 180 56 Q 186 68 182 82 Q 182 68 180 56 Z"),
    (HRH, "M 215 9 Q 222 22 225 40 Q 216 26 205 24 Z"), (HRH, "M 174 28 Q 166 44 160 60 Q 158 74 162 86 Q 154 70 158 54 Z"), (HRH, "M 196 22 Q 188 34 180 52 Q 182 36 196 22 Z"),
    (HRH, "M 204 48 Q 196 62 184 76 Q 190 60 204 48 Z"), (HRH, "M 222 70 Q 212 82 198 92 Q 208 78 222 70 Z"), (HRH, "M 243 41 Q 236 58 228 70 Q 232 54 243 41 Z"),
    (HRH, "M 250 74 Q 240 86 230 96 Q 236 82 250 74 Z"), (HRH, "M 144 59 Q 148 74 158 84 Q 148 80 144 70 Z"), (HRH, "M 160 98 Q 162 108 168 117 Q 166 106 168 98 Z")], width=0.9, line=HRD)
for s in ("M 175 30 Q 180 56 192 74", "M 197 24 Q 202 44 192 68", "M 214 22 Q 212 50 216 66 Q 214 82 200 94", "M 238 44 Q 232 66 222 78", "M 224 68 Q 226 88 208 102",
          "M 160 62 Q 160 80 170 94", "M 246 76 Q 236 90 220 100", "M 184 100 Q 176 94 170 96", "M 168 100 Q 166 108 168 116", "M 148 70 Q 154 84 162 90"):
    k.stroke(s, 1.0, HRD)
k.shape("M 171 102 Q 176 104 177 112 Q 175 118 172 116 Q 169 110 171 102 Z", SK, [(SKS, "M 172 104 Q 175 108 174 114 Z")], width=0.9, line=LINE)

# ── the figure alone, then the scene around him ─────────────────────────
k.save("goku_ssj_back")
if ink.TARGET:
    sys.exit()
OUT_W, OUT_H = k.w * k.out, k.h * k.out
figure = k.img.resize((OUT_W, OUT_H), Image.LANCZOS)
rng = np.random.default_rng(7)
Y, X = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32) / k.out          # reference coordinates


def noise(cell_x, cell_y):
    """Smooth random field in 0..1, stretched cells for clouds and ground."""
    small = rng.random((int(500 / cell_y) + 2, int(400 / cell_x) + 2)).astype(np.float32)
    return np.asarray(Image.fromarray(small).resize((OUT_W, OUT_H), Image.BICUBIC)).clip(0, 1)


def ramp(t, stops):
    """Colour for each value of t from (position, r, g, b) stops."""
    pos = [p[0] for p in stops]
    return np.dstack([np.interp(t, pos, [p[i] for p in stops]) for i in (1, 2, 3)]).astype(np.float32)


def over(base, colour, alpha):
    return base + (colour - base) * np.clip(alpha, 0, 1)[..., None]


# storm sky, hills, plain
sky = ramp(Y, ((0, 12, 22, 32), (150, 30, 54, 66), (260, 82, 116, 124), (342, 130, 156, 152)))
cloud = 0.55 * noise(90, 34) + 0.3 * noise(40, 14) + 0.15 * noise(16, 6)
sky = over(sky, np.array((6, 12, 22), np.float32), (cloud - 0.5) * 2.6 * np.clip((300 - Y) / 120, 0, 1))
sky = over(sky, np.array((112, 140, 142), np.float32), (0.47 - cloud) * 2.2 * np.clip(Y / 220, 0, 1))
plain = ramp(Y, ((342, 62, 118, 62), (356, 120, 176, 76), (420, 96, 164, 62), (500, 52, 116, 42)))
patch = 0.6 * noise(55, 7) + 0.4 * noise(18, 3)
plain = over(plain, np.array((36, 90, 42), np.float32), (patch - 0.56) * 3.4)
plain = over(plain, np.array((166, 200, 90), np.float32), (0.44 - patch) * 3.0)
plain = over(plain, np.array((150, 138, 92), np.float32), (noise(46, 9) - 0.7) * 3.0)
art = np.where((Y < 342)[..., None], sky, plain)
HILLS = (([(-5, 343), (-5, 318), (14, 308), (26, 311), (38, 324), (52, 321), (74, 336), (96, 343)], (86, 82, 66)),
         ([(52, 343), (84, 330), (96, 333), (112, 344)], (64, 88, 66)),
         ([(66, 343), (92, 333), (104, 336), (132, 343)], (58, 84, 74)),
         ([(262, 343), (292, 328), (308, 331), (330, 343)], (60, 84, 76)),
         ([(300, 343), (332, 316), (350, 304), (366, 312), (380, 309), (405, 322), (405, 343)], (80, 80, 66)))
for outline, colour in HILLS:
    m = Image.new("L", (OUT_W, OUT_H), 0)
    ImageDraw.Draw(m).polygon([(x * k.out, y * k.out) for x, y in outline], fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    art = over(art, over(np.full(art.shape, colour, np.float32), np.array((38, 54, 44), np.float32), (noise(5, 11) - 0.5) * 2), m)

# ── the aura: long straight streaks leaning outwards, feathered into hairlines ──
STREAKS = (  # tip x, tip y, foot x, foot y, half width, strength
    (24, 25, 82, 118, 15, 1.0), (58, -12, 96, 78, 14, 1.0), (96, -22, 92, 58, 12, 0.9), (118, -14, 112, 40, 9, 0.75),
    (41, 118, 76, 248, 14, 1.0), (5, 143, 66, 262, 15, 1.0), (8, 220, 66, 318, 15, 1.0), (24, 236, 76, 372, 13, 0.9),
    (9, 295, 80, 392, 16, 1.0), (10, 388, 92, 470, 17, 1.0), (36, 462, 108, 512, 14, 1.0),
    (376, 18, 330, 100, 15, 1.0), (334, -14, 318, 92, 14, 1.0), (304, -18, 297, 62, 11, 0.85), (282, -8, 284, 40, 8, 0.7),
    (393, 106, 346, 190, 15, 1.0), (398, 200, 348, 262, 14, 1.0), (376, 248, 332, 360, 13, 0.9), (398, 300, 330, 372, 15, 1.0),
    (396, 392, 320, 470, 17, 1.0), (368, 462, 296, 505, 13, 1.0),
    (116, 74, 124, 116, 4, 0.55), (93, 164, 111, 210, 5, 0.55), (96, 262, 104, 292, 3, 0.45), (110, 368, 118, 404, 3, 0.4),
    (310, 128, 290, 172, 5, 0.55), (303, 300, 297, 345, 3, 0.45))


def streak(field, tip, foot, half, strength, soft=0.65):
    """Add one tapering tongue of light: pointed at the tip, dissolving below the foot."""
    (tx, ty), (fx, fy) = tip, foot
    dx, dy = tx - fx, ty - fy
    length = float(np.hypot(dx, dy)) or 1.0
    reach = half * 2 + 4
    x0, x1 = sorted((tx, fx - dx * 0.7))
    y0, y1 = sorted((ty, fy - dy * 0.7))
    sl = (slice(max(0, int((y0 - reach) * k.out)), min(OUT_H, int((y1 + reach) * k.out))),
          slice(max(0, int((x0 - reach) * k.out)), min(OUT_W, int((x1 + reach) * k.out))))
    if sl[0].start >= sl[0].stop or sl[1].start >= sl[1].stop:
        return
    px, py = X[sl] - fx, Y[sl] - fy
    t = (px * dx + py * dy) / (length * length)
    across = np.abs(px * dy - py * dx) / length
    width = half * np.clip(1 - t, 0, 1) ** 0.8 * np.where(t < 0, np.clip(1 + t, 0.3, 1), 1)
    body = np.clip((width - across) / (width * soft + 0.35) + 0.12, 0, 1) * (width > 0.05)
    body *= np.clip((t + 0.7) / 0.7, 0, 1) * strength
    field[sl] = 1 - (1 - field[sl]) * (1 - body)


halo = np.zeros(X.shape, np.float32)
core = np.zeros(X.shape, np.float32)
for tx, ty, fx, fy, half, power in STREAKS:
    streak(halo, (tx + (tx - fx) * 0.03, ty + (ty - fy) * 0.03), (fx, fy), half * 2.1, 0.52 * power, 1.0)
    streak(core, (tx, ty), (fx, fy), half * 1.2, 0.92 * power)
    dx, dy = tx - fx, ty - fy
    length = np.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    for _ in range(int(3 + half * 0.8)):                              # the feathering: hairlines alongside, ragged ends
        off = rng.uniform(-1.0, 1.0) * half
        at = rng.uniform(0.05, 0.7)
        foot = (fx + dx * (at - 0.35) + nx * off, fy + dy * (at - 0.35) + ny * off)
        end = min(1.04, at + rng.uniform(0.15, 0.55))
        tip = (fx + dx * end + nx * off * 0.45, fy + dy * end + ny * off * 0.45)
        streak(core, tip, foot, rng.uniform(0.7, 2.4), rng.uniform(0.3, 0.75) * power)
for side in (-1, 1):                                                  # the steady glow each wall stands in
    column = np.clip(1 - np.abs(X - (200 + side * (118 + (Y - 250) * -0.1))) / 34, 0, 1) ** 1.3
    halo = 1 - (1 - halo) * (1 - column * 0.68 * np.clip(Y / 120, 0.25, 1))
foot_glow = np.exp(-(((X - 200) / 46) ** 2 + ((Y - 505) / 60) ** 2))
halo = 1 - (1 - halo) * (1 - foot_glow * 0.9)


def blur(field, radius):
    im = Image.fromarray((np.clip(field, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius * k.out)), np.float32) / 255


halo, core = blur(halo, 4.5), blur(core, 0.8)
art = over(art, ramp(halo, ((0, 150, 120, 20), (0.5, 222, 188, 40), (1, 255, 234, 92))), halo * 0.92)
art = over(art, ramp(core, ((0, 216, 180, 30), (0.45, 252, 220, 44), (0.75, 255, 241, 76), (1, 255, 252, 168))), core * 1.12)

# a close glow hugging the figure, then the figure, lit from the aura along its edges
alpha = figure.getchannel("A")
art = over(art, np.array((255, 226, 70), np.float32), blur(np.asarray(alpha, np.float32) / 255, 4.0) * 1.5)
art = over(art, np.array((255, 250, 180), np.float32), blur(np.asarray(alpha, np.float32) / 255, 1.3) * 1.2)
body = np.asarray(figure.convert("RGB"), np.float32)
cover = np.asarray(alpha, np.float32) / 255
inner = np.asarray(alpha.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
body = over(body, np.array((255, 238, 140), np.float32), np.clip(cover - inner, 0, 1) * 0.85)
art = over(art, body, cover)

small = Image.fromarray(np.clip(art, 0, 255).astype(np.uint8))
small.save(OUT_DIR / "goku_ssj_scene.png")
if len(sys.argv) > 1:
    ref = Image.open(sys.argv[1]).convert("RGB").resize(small.size, Image.LANCZOS)
    sheet = Image.new("RGB", (small.width * 2 + 20, small.height), (30, 32, 44))
    sheet.paste(ref, (0, 0))
    sheet.paste(small, (small.width + 20, 0))
    sheet.save(OUT_DIR / "goku_ssj_compare.png")
