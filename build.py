# -*- coding: utf-8 -*-
"""地図データ（地球地図日本 由来の TopoJSON）をパズル用に加工し、src/template.html に埋めて index.html を作る。

    python build.py
"""
import csv
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
TOL = 0.0035          # 線の間引きの許容誤差（度）
MIN_AREA = 0.006      # これより小さい島は省く（度²。およそ60km²）
K = 1000              # 1度 = 1000 単位
LON0, LAT0 = 128.3, 46.0
COS = math.cos(math.radians(36.5))
OKI_SHIFT = (1.55, 4.3)   # 沖縄本島を九州の南西の「わく」の中へ動かす量（経度・緯度）

# id: (名前, 県庁所在地, 地方)
PREFS = {
    1: ('北海道', '札幌市', 0),
    2: ('青森県', '青森市', 1), 3: ('岩手県', '盛岡市', 1), 4: ('宮城県', '仙台市', 1), 5: ('秋田県', '秋田市', 1),
    6: ('山形県', '山形市', 1), 7: ('福島県', '福島市', 1),
    8: ('茨城県', '水戸市', 2), 9: ('栃木県', '宇都宮市', 2), 10: ('群馬県', '前橋市', 2), 11: ('埼玉県', 'さいたま市', 2),
    12: ('千葉県', '千葉市', 2), 13: ('東京都', '東京', 2), 14: ('神奈川県', '横浜市', 2),
    15: ('新潟県', '新潟市', 3), 16: ('富山県', '富山市', 3), 17: ('石川県', '金沢市', 3), 18: ('福井県', '福井市', 3),
    19: ('山梨県', '甲府市', 3), 20: ('長野県', '長野市', 3), 21: ('岐阜県', '岐阜市', 3), 22: ('静岡県', '静岡市', 3),
    23: ('愛知県', '名古屋市', 3),
    24: ('三重県', '津市', 4), 25: ('滋賀県', '大津市', 4), 26: ('京都府', '京都市', 4), 27: ('大阪府', '大阪市', 4),
    28: ('兵庫県', '神戸市', 4), 29: ('奈良県', '奈良市', 4), 30: ('和歌山県', '和歌山市', 4),
    31: ('鳥取県', '鳥取市', 5), 32: ('島根県', '松江市', 5), 33: ('岡山県', '岡山市', 5), 34: ('広島県', '広島市', 5),
    35: ('山口県', '山口市', 5),
    36: ('徳島県', '徳島市', 6), 37: ('香川県', '高松市', 6), 38: ('愛媛県', '松山市', 6), 39: ('高知県', '高知市', 6),
    40: ('福岡県', '福岡市', 7), 41: ('佐賀県', '佐賀市', 7), 42: ('長崎県', '長崎市', 7), 43: ('熊本県', '熊本市', 7),
    44: ('大分県', '大分市', 7), 45: ('宮崎県', '宮崎市', 7), 46: ('鹿児島県', '鹿児島市', 7), 47: ('沖縄県', '那覇市', 7),
}
REGIONS = [
    ('北海道地方', '１道', '#4aa8e0'),
    ('東北地方', '６県', '#2fb39a'),
    ('関東地方', '１都６県', '#f2913d'),
    ('中部地方', '９県', '#86bf45'),
    ('近畿地方', '２府５県', '#a584f0'),
    ('中国地方', '５県', '#efc13a'),
    ('四国地方', '４県', '#f0739b'),
    ('九州地方', '８県', '#e5604f'),
]


def proj(lon, lat):
    return ((lon - LON0) * COS * K, (LAT0 - lat) * K)


def dp(pts, tol):
    """Douglas-Peucker。両はしの点は必ず残す。"""
    if len(pts) < 3:
        return pts[:]
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a][0] * COS, pts[a][1]
        bx, by = pts[b][0] * COS, pts[b][1]
        dx, dy = bx - ax, by - ay
        den = dx * dx + dy * dy
        best, bi = -1.0, -1
        for i in range(a + 1, b):
            px, py = pts[i][0] * COS, pts[i][1]
            if den == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / den))
                d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if d > best:
                best, bi = d, i
        if best > tol and bi > 0:
            keep[bi] = True
            stack.append((a, bi))
            stack.append((bi, b))
    return [p for p, k in zip(pts, keep) if k]


def simplify_arc(pts):
    if pts[0] == pts[-1] and len(pts) > 4:      # 島のように閉じた線：いちばん遠い点で二つに分ける
        far = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
        return dp(pts[:far + 1], TOL)[:-1] + dp(pts[far:], TOL)
    return dp(pts, TOL)


def area_centroid(ring):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    a /= 2
    if abs(a) < 1e-12:
        return 0.0, ring[0]
    return abs(a), (cx / (6 * a), cy / (6 * a))


def inside(pt, ring):
    x, y = pt
    r = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            r = not r
    return r


def dist_to_ring(pt, ring):
    x, y = pt
    best = 1e18
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = x1 - x0, y1 - y0
        den = dx * dx + dy * dy
        t = 0 if den == 0 else max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / den))
        best = min(best, math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)))
    return best


def label_point(ring):
    """形のいちばん「内がわ」の点（名前を書く位置）"""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    best, bp = -1, ((x0 + x1) / 2, (y0 + y1) / 2)
    n = 28
    for i in range(1, n):
        for j in range(1, n):
            p = (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n)
            if inside(p, ring):
                # 横長の名前を書くので、左右のよゆうを少し重く見る
                d = dist_to_ring(p, ring)
                if d > best:
                    best, bp = d, p
    return bp


def path_d(rings):
    out = []
    for r in rings:
        pts = [(round(x), round(y)) for x, y in r]
        ded = [pts[0]]
        for p in pts[1:]:
            if p != ded[-1]:
                ded.append(p)
        if len(ded) > 1 and ded[0] == ded[-1]:
            ded.pop()
        if len(ded) < 3:
            continue
        s = 'M%d %d' % ded[0]
        px, py = ded[0]
        parts = []
        for x, y in ded[1:]:
            parts.append('%d %d' % (x - px, y - py))
            px, py = x, y
        out.append(s + 'l' + ' '.join(parts) + 'z')
    return ''.join(out).replace(' -', '-')


def main():
    topo = json.loads((ROOT / 'data' / 'japan.topojson').read_text(encoding='utf-8'))
    sx, sy = topo['transform']['scale']
    tx, ty = topo['transform']['translate']
    arcs = []
    for a in topo['arcs']:
        x = y = 0
        pts = []
        for dx, dy in a:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(simplify_arc(pts))

    def ring_pts(ring):
        pts = []
        for i in ring:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(a if not pts else a[1:])
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        return pts

    caps = {}
    with open(ROOT / 'data' / 'prefecturalCapital.csv', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            caps[int(row['id'])] = (float(row['lon']), float(row['lat']))

    prefs, hoppo, npts = [], [], 0
    for g in topo['objects']['japan']['geometries']:
        pid = g['properties']['id']
        name, cap, reg = PREFS[pid]
        polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
        rings = []
        for poly in polys:
            r = ring_pts(poly[0])          # 外がわの線だけ使う
            if len(r) < 3:
                continue
            a, c = area_centroid([(x * COS, y) for x, y in r])
            rings.append((a, (c[0] / COS, c[1]), r))
        rings.sort(key=lambda t: -t[0])
        main_ring = rings[0]
        keep = []
        for a, c, r in rings:
            if pid == 1 and r is not main_ring[2] and c[0] > 145.4:
                if a > 0.002:
                    hoppo.append(r)          # 北方領土はピースにせず、地図にかいておく
                continue
            if pid == 47 and not (127.5 < c[0] < 128.45 and 26.0 < c[1] < 27.0):
                continue                      # 沖縄は本島だけ
            if pid == 46 and c[1] < 29.8:
                continue                      # 奄美群島などは省く
            if pid == 13 and c[1] < 35.0:
                continue                      # 伊豆・小笠原の島々は省く
            if a < MIN_AREA and r is not main_ring[2]:
                continue
            keep.append(r)
        shift = OKI_SHIFT if pid == 47 else (0, 0)
        prj = [[proj(x + shift[0], y + shift[1]) for x, y in r] for r in keep]
        xs = [p[0] for r in prj for p in r]
        ys = [p[1] for r in prj for p in r]
        lp = label_point(prj[0])
        clon, clat = caps[pid]
        cx, cy = proj(clon + shift[0], clat + shift[1])
        npts += sum(len(r) for r in prj)
        prefs.append(dict(id=pid, n=name, c=cap, r=reg, d=path_d(prj),
                          b=[round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))],
                          l=[round(lp[0]), round(lp[1])], k=[round(cx), round(cy)]))
    prefs.sort(key=lambda p: p['id'])
    hop = [[proj(x, y) for x, y in r] for r in hoppo]
    data = dict(prefs=prefs, regions=[dict(n=n, s=s, col=c) for n, s, c in REGIONS], hoppo=path_d(hop),
                hoppoBox=[round(min(p[0] for r in hop for p in r)), round(min(p[1] for r in hop for p in r)),
                          round(max(p[0] for r in hop for p in r)), round(max(p[1] for r in hop for p in r))] if hop else None)
    data['song'] = json.loads((ROOT / 'data' / 'song.json').read_text(encoding='utf-8'))   # song/make_song.py が作る
    data['songR'] = json.loads((ROOT / 'data' / 'song_r.json').read_text(encoding='utf-8'))  # song/make_regions.py が作る
    js = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    tpl = (ROOT / 'src' / 'template.html').read_text(encoding='utf-8')
    assert '/*__DATA__*/' in tpl
    (ROOT / 'index.html').write_text(tpl.replace('/*__DATA__*/', 'const DATA=' + js + ';'), encoding='utf-8', newline='\n')
    sys.stdout.reconfigure(encoding='utf-8')
    print('prefs', len(prefs), 'points', npts, 'data', len(js), 'bytes', 'hoppo rings', len(hop))
    for p in prefs:
        if p['id'] in (1, 13, 27, 37, 42, 46, 47):
            print(' ', p['n'], p['b'], p['l'], p['k'], len(p['d']))


if __name__ == '__main__':
    main()
