"""One wordless alibi, rendered with Python's standard library alone."""
import math
import os
import struct
import zlib
from pathlib import Path

S = 2
W = H = 1024
INK = (83, 48, 36)
ROWS = []


def span(y, x0, x1, color):
    """Clipped scanline, with optional straight-alpha compositing in C loops."""
    if not 0 <= y < H * S:
        return
    x0, x1 = max(0, x0), min(W * S, x1)
    if x0 >= x1:
        return
    a = color[3] if len(color) == 4 else 255
    start, end = x0 * 3, x1 * 3
    if a == 255:
        ROWS[y][start:end] = bytes(color[:3]) * (x1 - x0)
    elif a:
        part = ROWS[y][start:end]
        for c in range(3):
            table = bytes((v * (255 - a) + color[c] * a + 127) // 255 for v in range(256))
            part[c::3] = part[c::3].translate(table)
        ROWS[y][start:end] = part


def polygon(points, color):
    p = [(x * S, y * S) for x, y in points]
    edges = list(zip(p, p[1:] + p[:1]))
    for y in range(max(0, math.ceil(min(b for _, b in p) - .5)),
                   min(H * S, math.ceil(max(b for _, b in p) - .5))):
        scan = y + .5
        hits = sorted(x0 + (scan - y0) * (x1 - x0) / (y1 - y0)
                      for (x0, y0), (x1, y1) in edges
                      if min(y0, y1) <= scan < max(y0, y1))
        for left, right in zip(hits[::2], hits[1::2]):
            span(y, math.ceil(left - .5), math.ceil(right - .5), color)


def ellipse(x, y, rx, ry, color, angle=0):
    if angle:
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        polygon([(x + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
                  y + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
                 for t in [i * math.tau / 80 for i in range(80)]], color)
        return
    x, y, rx, ry = x * S, y * S, rx * S, ry * S
    for iy in range(max(0, math.ceil(y - ry - .5)), min(H * S, math.ceil(y + ry - .5))):
        half = rx * math.sqrt(max(0, 1 - ((iy + .5 - y) / ry) ** 2))
        span(iy, math.ceil(x - half - .5), math.ceil(x + half - .5), color)


def line(points, color, width):
    r = width / 2
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        if not d:
            continue
        dx, dy = -(y1 - y0) * r / d, (x1 - x0) * r / d
        polygon([(x0 + dx, y0 + dy), (x1 + dx, y1 + dy),
                 (x1 - dx, y1 - dy), (x0 - dx, y0 - dy)], color)
    for x, y in points:
        ellipse(x, y, r, r, color)


def curve(start, *segments):
    points = [start]
    for segment in segments:
        if len(segment) == 2:
            points.append(segment)
            continue
        x0, y0 = points[-1]
        x1, y1, x2, y2, x3, y3 = segment
        for i in range(1, 21):
            t = i / 20
            u = 1 - t
            points.append((u**3*x0 + 3*u*u*t*x1 + 3*u*t*t*x2 + t**3*x3,
                           u**3*y0 + 3*u*u*t*y1 + 3*u*t*t*y2 + t**3*y3))
    return points


def shape(points, color, width=5, edge=INK):
    polygon(points, color)
    if width:
        line(points + [points[0]], edge, width)


def stroke(start, segments, color, width):
    line(curve(start, *segments), color, width)


def pawprint(x, y, scale=1, angle=-20):
    a = math.radians(angle)
    def pad(dx, dy, rx, ry):
        px = x + (dx * math.cos(a) - dy * math.sin(a)) * scale
        py = y + (dx * math.sin(a) + dy * math.cos(a)) * scale
        ellipse(px, py, rx * scale, ry * scale, (91, 51, 32), angle)
    pad(0, 5, 12, 10)
    for values in [(-15, -8, 5, 6), (-6, -17, 5, 7), (6, -17, 5, 7), (16, -8, 5, 6)]:
        pad(*values)


def backdrop():
    for y in range(H * S):
        t = min(1, y / (620 * S))
        color = (int(252 - 15*t), int(237 - 26*t), int(212 - 26*t))
        ROWS.append(bytearray(bytes(color) * (W * S)))
    # Quiet window, broad warm light, rounded wall trim.
    for r in range(10, 0, -1):
        ellipse(305, 290, 210+r*20, 220+r*18, (255, 248, 218, 8))
    shape([(55, 76), (229, 76), (229, 485), (55, 485)], (222, 191, 153), 0)
    shape([(68, 87), (218, 87), (218, 473), (68, 473)], (255, 249, 224), 0)
    line([(142, 90), (142, 470)], (233, 212, 178), 9)
    line([(70, 277), (216, 277)], (233, 212, 178), 9)
    line([(41, 491), (236, 491)], (217, 175, 132), 12)
    # A single lamp gives cozy kitchen context without competing with face.
    line([(835, 0), (835, 99)], (147, 110, 82), 5)
    ellipse(835, 185, 127, 88, (255, 229, 172, 35))
    shape(curve((771, 155), (780, 118, 796, 99, 835, 98),
                (873, 99, 891, 120, 899, 155)), (129, 157, 140), 4, (98, 121, 107))
    ellipse(835, 156, 65, 11, (255, 234, 182))
    # Table and edge: lower forty percent.
    polygon([(0, 613), (1024, 613), (1024, 1024), (0, 1024)], (198, 137, 86))
    polygon([(0, 626), (1024, 626), (1024, 980), (0, 980)], (218, 163, 107))
    line([(0, 617), (1024, 617)], (156, 99, 61), 9)
    polygon([(85, 631), (193, 631), (324, 977), (175, 977)], (250, 210, 144, 50))
    polygon([(210, 631), (246, 631), (422, 977), (370, 977)], (255, 220, 159, 30))
    for y, bend in [(693, 8), (810, -12), (937, 10)]:
        stroke((0, y), [(295, y+bend, 682, y-bend, 1024, y+5)], (166, 112, 69, 90), 2)
    for x, y in [(84, 753), (909, 931), (139, 910), (938, 667)]:
        stroke((x-42, y), [(x-9, y-8, x+19, y-6, x+51, y)], (175, 119, 73, 85), 2)
    line([(0, 982), (1024, 982)], (174, 111, 65), 6)


def spill():
    ellipse(771, 859, 194, 69, (112, 68, 39, 45))
    shape(curve((713, 782), (676, 791, 701, 815, 648, 821),
                (598, 826, 610, 847, 640, 850),
                (666, 856, 611, 876, 655, 893),
                (700, 918, 779, 890, 803, 903),
                (843, 923, 878, 897, 860, 880),
                (903, 880, 927, 847, 888, 833),
                (864, 817, 815, 840, 796, 815),
                (774, 794, 752, 770, 713, 782)), (88, 48, 31), 4, (115, 63, 35))
    shape(curve((711, 804), (693, 835, 663, 830, 656, 844),
                (703, 840, 694, 870, 741, 872),
                (787, 879, 814, 862, 854, 860),
                (840, 846, 809, 860, 789, 839),
                (764, 817, 744, 803, 711, 804)), (114, 63, 37), 0)
    stroke((672, 876), [(708, 892, 747, 882, 772, 882)], (228, 165, 98), 5)
    stroke((790, 888), [(812, 896, 832, 894, 839, 888)], (248, 202, 132), 3)
    stroke((628, 840), [(634, 835, 646, 833, 655, 834)], (204, 137, 78), 3)
    for x, y, rx, ry in [(598, 886, 10, 5), (936, 865, 9, 5), (879, 925, 13, 6), (624, 914, 6, 4)]:
        ellipse(x, y, rx, ry, (104, 55, 31))
        ellipse(x-2, y-1, rx*.35, 1, (211, 148, 83))
    # One trail only. Prints become smaller as they approach culprit.
    pawprint(594, 833, .95, -32)
    pawprint(576, 779, .83, -20)
    pawprint(567, 731, .72, -5)


def cat():
    orange = (231, 146, 62)
    light = (248, 179, 86)
    cream = (255, 232, 185)
    stripe = (179, 91, 42)
    ellipse(369, 812, 214, 40, (101, 63, 37, 48))
    # Upright pear-shaped body, warm right-side shade.
    shape(curve((293, 454), (223, 499, 202, 681, 218, 764),
                (231, 826, 472, 833, 504, 775),
                (534, 709, 495, 505, 438, 466),
                (392, 439, 336, 439, 293, 454)), orange, 7)
    shape(curve((424, 491), (481, 516, 521, 737, 483, 784),
                (470, 807, 442, 810, 423, 810),
                (458, 711, 449, 585, 424, 491)), (210, 117, 47), 0)
    shape(curve((321, 479), (269, 559, 270, 672, 298, 766),
                (316, 801, 389, 809, 421, 776),
                (448, 687, 432, 554, 400, 483)), cream, 0)
    # Outer haunch stripes.
    for p in [curve((241, 576), (272, 580, 282, 589, 285, 602), (260, 596, 248, 594, 236, 595)),
              curve((224, 632), (254, 636, 269, 649, 269, 661), (246, 655, 233, 651, 222, 651)),
              curve((478, 568), (455, 582, 453, 594, 453, 605), (471, 597, 482, 592, 485, 587)),
              curve((494, 632), (468, 644, 468, 657, 466, 669), (485, 663, 496, 658, 499, 653))]:
        polygon(p, stripe)
    # Prim planted front leg.
    shape(curve((323, 624), (314, 683, 308, 751, 317, 786),
                (326, 811, 388, 809, 395, 786),
                (395, 732, 382, 671, 379, 644)), (255, 224, 173), 5)
    for x in [339, 362, 383]:
        stroke((x, 781), [(x-2, 786, x-2, 794, x, 798)], (184, 131, 81), 3)
    # Lifted foreleg: clear gap under hand, turned outward in a false oath.
    shape(curve((432, 575), (443, 614, 457, 658, 488, 662),
                (524, 665, 553, 629, 564, 601),
                (588, 604, 608, 580, 601, 552),
                (600, 536, 590, 525, 578, 530),
                (568, 514, 550, 514, 542, 527),
                (523, 516, 511, 529, 513, 548),
                (498, 562, 511, 585, 527, 591),
                (518, 608, 504, 617, 497, 610),
                (482, 592, 476, 567, 469, 551)), light, 6)
    ellipse(558, 563, 22, 20, (212, 140, 103), -10)
    ellipse(541, 538, 7, 9, (225, 155, 120), -12)
    ellipse(563, 534, 7, 9, (225, 155, 120), -12)
    ellipse(584, 544, 7, 9, (225, 155, 120), -12)
    # One dark coffee smear on lifted paw quietly echoes evidence below.
    stroke((543, 575), [(550, 583, 561, 587, 568, 578)], (103, 58, 34), 5)
    # Neatly curled tail makes strong seated silhouette.
    tail = curve((233, 715), (166, 730, 165, 793, 233, 816),
                 (304, 842, 422, 842, 458, 817),
                 (482, 802, 479, 781, 457, 776),
                 (439, 773, 425, 796, 386, 797),
                 (305, 803, 219, 788, 223, 765),
                 (225, 751, 242, 753, 252, 746),
                 (263, 734, 252, 714, 233, 715))
    shape(tail, light, 6)
    for p in [[(192, 749), (207, 754), (223, 776), (209, 788), (195, 773)],
              [(251, 798), (269, 802), (260, 824), (241, 820)],
              [(322, 802), (342, 802), (341, 836), (321, 835)],
              [(394, 796), (409, 790), (421, 830), (402, 834)]]:
        polygon(p, (187, 99, 43))
    stroke((232, 804), [(284, 824, 375, 830, 419, 816)], (255, 207, 127), 4)

    # Head coordinates rotated together: genuine small head tilt.
    ca, sa = math.cos(-.105), math.sin(-.105)
    def pt(x, y):
        return 366+(x-366)*ca-(y-366)*sa, 369+(x-366)*sa+(y-366)*ca
    def hp(points, color, width=0, edge=INK):
        shape([pt(x, y) for x, y in points], color, width, edge)
    def he(x, y, rx, ry, color):
        hp([(x+rx*math.cos(i*math.tau/80), y+ry*math.sin(i*math.tau/80)) for i in range(80)], color)
    def hl(points, color, width):
        line([pt(x, y) for x, y in points], color, width)
    # Ears have broad readable pink interiors.
    hp(curve((211, 293), (194, 250, 199, 168, 215, 146),
             (229, 143, 291, 193, 301, 227)), light, 7)
    hp(curve((433, 228), (453, 191, 510, 158, 525, 166),
             (543, 200, 531, 270, 517, 295)), orange, 7)
    hp(curve((223, 183), (220, 205, 220, 242, 230, 264),
             (246, 248, 263, 234, 271, 226)), (221, 143, 126))
    hp(curve((505, 199), (486, 207, 468, 224, 459, 241),
             (482, 254, 498, 269, 509, 276)), (221, 143, 126))
    hp(curve((207, 294), (223, 239, 292, 217, 368, 218),
             (464, 214, 521, 254, 536, 321),
             (550, 343, 552, 373, 541, 392),
             (557, 402, 549, 417, 534, 425),
             (517, 482, 437, 514, 365, 510),
             (283, 510, 210, 478, 194, 430),
             (177, 421, 174, 410, 189, 399),
             (175, 366, 187, 319, 207, 294)), light, 7)
    hp(curve((491, 278), (541, 332, 534, 415, 502, 452),
             (473, 485, 422, 499, 397, 507),
             (479, 511, 525, 471, 534, 425),
             (549, 417, 557, 402, 541, 392),
             (552, 373, 550, 343, 536, 321),
             (528, 301, 512, 288, 491, 278)), (231, 147, 66))
    # Forehead M, small cheek stripes; keep eye whites untouched.
    for p in [curve((307, 228), (317, 254, 324, 272, 336, 283),
                    (335, 254, 341, 240, 347, 222)),
              curve((356, 221), (361, 247, 365, 267, 376, 276),
                    (385, 256, 387, 237, 386, 219)),
              curve((397, 221), (400, 246, 405, 265, 416, 279),
                    (421, 256, 428, 243, 436, 229)),
              [(195, 355), (219, 365), (231, 378), (196, 373)],
              [(194, 394), (220, 400), (234, 415), (198, 412)],
              [(533, 352), (509, 365), (499, 379), (538, 370)],
              [(537, 393), (511, 402), (500, 417), (535, 409)]]:
        hp(p, stripe)
    # Muzzle, blush, and impossibly wide eyes looking HIGH LEFT, away from mug.
    he(366, 447, 104, 53, cream)
    he(251, 420, 27, 13, (230, 139, 105))
    he(480, 419, 27, 13, (230, 139, 105))
    for x in (286, 443):
        he(x, 357, 66, 76, INK)
        he(x, 355, 60, 70, (255, 253, 236))
        he(x-14, 331, 29, 36, (138, 157, 107))
        he(x-17, 326, 20, 30, (44, 54, 42))
        he(x-24, 311, 9, 12, (255, 255, 249))
        he(x-8, 339, 4, 5, (247, 244, 215))
    # Raised brows emphasize strenuous innocence, not anger.
    hl(curve((252, 270), (263, 257, 280, 254, 295, 259)), INK, 6)
    hl(curve((417, 256), (432, 249, 449, 251, 460, 261)), INK, 6)
    hp(curve((351, 425), (359, 419, 375, 419, 383, 425),
             (379, 435, 371, 441, 367, 441),
             (361, 440, 354, 433, 351, 425)), (180, 106, 91), 3)
    hl([(367, 441), (367, 451)], INK, 3)
    hl(curve((350, 453), (360, 460, 376, 460, 386, 452)), INK, 3.5)
    for x in [325, 407]:
        for dx, dy in [(0, 0), (10, 6), (0, 12)]:
            he(x+dx, 439+dy, 2, 2, (155, 106, 70))
    for points in [curve((284, 445), (242, 429, 202, 430, 160, 434)),
                   curve((281, 456), (237, 452, 199, 459, 159, 470)),
                   curve((288, 468), (249, 473, 224, 488, 204, 501)),
                   curve((444, 443), (483, 426, 533, 425, 568, 430)),
                   curve((448, 456), (493, 449, 536, 456, 579, 467)),
                   curve((443, 468), (483, 474, 511, 488, 532, 499))]:
        hl(points, (103, 67, 45), 2.5)
    # A modest broken halo, offset by the ridiculously obvious evidence.
    stroke((294, 154), [(310, 137, 405, 126, 443, 141)], (255, 250, 215), 11)
    stroke((294, 154), [(310, 137, 405, 126, 443, 141)], (214, 167, 78), 3)


def mug():
    # Horizontal axis: rim on left, base on right, handle beyond body.
    ellipse(807, 800, 152, 32, (77, 50, 36, 50))
    handle = curve((865, 683), (954, 659, 988, 696, 966, 741),
                   (954, 767, 917, 772, 884, 753))
    line(handle, INK, 32)
    line(handle, (52, 123, 126), 22)
    line(curve((905, 688), (949, 682, 964, 704, 947, 728)), (125, 185, 174), 5)
    shape(curve((714, 674), (764, 668, 840, 662, 884, 673),
                (922, 702, 927, 769, 893, 795),
                (862, 806, 771, 814, 716, 810)), (49, 133, 139), 6)
    shape(curve((718, 756), (771, 775, 863, 778, 910, 758),
                (910, 774, 902, 788, 893, 795),
                (861, 806, 769, 814, 716, 810)), (34, 100, 110), 0)
    shape(curve((744, 686), (797, 678, 847, 679, 875, 682),
                (886, 686, 884, 699, 876, 702),
                (834, 695, 787, 699, 748, 704)), (111, 184, 180), 0)
    stroke((881, 687), [(903, 704, 906, 749, 892, 772)], (144, 197, 181), 3)
    ellipse(716, 742, 48, 72, INK)
    ellipse(713, 741, 44, 68, (220, 231, 205))
    ellipse(715, 742, 34, 57, (48, 86, 85))
    ellipse(713, 750, 29, 48, (64, 36, 26))
    # Coffee must visibly touch rim and puddle, never float nearby.
    shape(curve((688, 770), (689, 789, 699, 804, 694, 819),
                (704, 826, 727, 829, 739, 821),
                (725, 810, 730, 792, 733, 774),
                (720, 785, 704, 784, 688, 770)), (93, 49, 29), 0)
    stroke((696, 784), [(700, 797, 705, 810, 703, 818)], (180, 112, 57), 4)
    stroke((684, 714), [(678, 738, 681, 761, 688, 770)], (255, 249, 214), 4)
    # Two airy wisps keep the incident visibly fresh.
    for x, y in [(659, 755), (745, 658)]:
        stroke((x, y), [(x-20, y-20, x+15, y-35, x+2, y-57),
                        (x-10, y-77, x+3, y-85, x+5, y-95)], (255, 240, 209, 150), 6)


def encode():
    # Exact 2x2 box filter. Only final million pixels use a Python pixel loop.
    raw = bytearray()
    for y in range(H):
        top, bottom = ROWS[y*2], ROWS[y*2+1]
        row = bytearray(W*3)
        for x in range(W):
            a, b = x*6, x*3
            for c in range(3):
                row[b+c] = (top[a+c] + top[a+c+3] + bottom[a+c] + bottom[a+c+3] + 2)//4
        raw.append(0)
        raw.extend(row)
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind+data) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def main():
    backdrop()
    spill()
    cat()
    mug()
    # Nested elliptical masks darken corners gently, without texture noise.
    for radius in range(590, 831, 30):
        for y in range(H*S):
            dy = (y+.5)/S - 480
            half = math.sqrt(max(0, radius*radius-dy*dy))
            span(y, 0, int((512-half)*S), (101, 61, 36, 3))
            span(y, int((512+half)*S), W*S, (101, 61, 36, 3))
    data = encode()
    assert len(data) < 1024*1024
    out = Path(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output'))
    out.mkdir(parents=True, exist_ok=True)
    (out / 'entry.png').write_bytes(data)
    (out / 'entry.png').chmod(0o644)


if __name__ == '__main__':
    main()
