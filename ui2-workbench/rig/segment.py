#!/usr/bin/env python3
"""Programmatic part segmentation for flat mascot PNGs (no redraw).
Layers: base (eyes/mouth/accessory inpainted), accessory, eyeL, eyeR, mouth.
All layers full-frame 512x512 RGBA so rest composite == original cutout.
"""
import sys, json
import numpy as np
import cv2
from PIL import Image

def bg_alpha(img):
    """GrabCut background removal. The old border flood-fill by colour
    distance ate pale head-tops/ears whose colour is within ~20/255 of the
    beige backdrop (rig-01 v1: black notch in the cap). GrabCut's graph cut
    follows the shading edge instead. Mask init: 10px border = sure bg,
    central ellipse = sure fg, rest probable fg. Then fill interior holes
    (eye highlights), keep the largest component, and build a soft alpha
    from the signed distance field (slight inset to kill backdrop halo)."""
    h, w = img.shape[:2]
    mask = np.full((h, w), cv2.GC_PR_FGD, np.uint8)
    mask[:10] = mask[-10:] = cv2.GC_BGD
    mask[:, :10] = mask[:, -10:] = cv2.GC_BGD
    cv2.ellipse(mask, (w // 2, int(h * 0.55)), (int(w * 0.22), int(h * 0.30)),
                0, 0, 360, int(cv2.GC_FGD), -1)
    bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(cv2.cvtColor(img, cv2.COLOR_RGB2BGR), mask, None,
                bgd, fgd, 5, cv2.GC_INIT_WITH_MASK)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    # fill interior holes: bg = component of ~fg touching the border
    n, lab = cv2.connectedComponents((fg == 0).astype(np.uint8), connectivity=4)
    border_labels = set(np.unique(np.concatenate(
        [lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg[~np.isin(lab, list(border_labels))] = 255
    # keep largest component only (drop halo shards)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((fg > 0).astype(np.uint8), 8)
    if n > 2:
        main = 1 + int(np.argmax(stats[1:, 4]))
        fg[lab != main] = 0
    return soft_alpha(fg), fg == 0

def soft_alpha(fg):
    fg = (fg > 0).astype(np.uint8) * 255
    d_in = cv2.distanceTransform(fg, cv2.DIST_L2, 5)
    d_out = cv2.distanceTransform(255 - fg, cv2.DIST_L2, 5)
    sd = d_in - d_out  # signed distance to silhouette edge, px
    a = np.clip((sd - 0.5) / 2.5 + 0.5, 0, 1)
    return (a * 255).astype(np.uint8)

def flat_bg_alpha(img):
    """00 本体专用：背景是中性平灰（232）与白色本体高光同色，GrabCut
    颜色模型分不开（首切剪影=整矩形、背景盒可见）。改法：边框中位色
    flood-fill（tol=3）+ 27px 椭圆 closing 补高光漏吃缺口 + 去地板影
    （底部带低饱和亮像素）+ 最大连通域 + 填洞。耳尖/头顶仍有小缺口，
    诚实标注在 rig/README。"""
    border = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.abs(img.astype(int) - bg).max(axis=2)
    n, lab = cv2.connectedComponents((dist <= 3).astype(np.uint8), 4)
    bl = set(np.unique(np.concatenate(
        [lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = ~np.isin(lab, list(bl))
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))) > 0
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    shadow = np.zeros_like(fg); shadow[440:, :] = True
    fg = fg & ~(shadow & (hsv[:, :, 1] < 22) & (hsv[:, :, 2] > 180))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), 8)
    fg = lab == (1 + int(np.argmax(stats[1:, 4])))
    n, lab = cv2.connectedComponents((~fg).astype(np.uint8), 4)
    bl = set(np.unique(np.concatenate(
        [lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = ~np.isin(lab, list(bl))
    return soft_alpha(fg)

def dark_blobs(img, alpha):
    """Eyes: darkest connected components in upper-middle band."""
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    mask = ((gray < 95) & (alpha > 200)).astype(np.uint8)
    # restrict to face band
    band = np.zeros_like(mask); band[110:330, 90:422] = 1
    mask &= band
    n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, connectivity=8)
    comps = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if 120 <= area <= 2600 and 14 <= w <= 70 and 18 <= h <= 80:
            comps.append(dict(i=i, x=int(x), y=int(y), w=int(w), h=int(h),
                              area=int(area), cx=float(cent[i][0]), cy=float(cent[i][1])))
    comps.sort(key=lambda c: -c['area'])
    eyes = sorted(comps[:2], key=lambda c: c['cx'])
    return eyes, gray

def find_mouth(gray, alpha, eyes):
    if len(eyes) < 2: return None
    cx = (eyes[0]['cx'] + eyes[1]['cx']) / 2
    cy = max(e['cy'] for e in eyes)
    roi = np.zeros(gray.shape, np.uint8)
    roi[int(cy)+16:int(cy)+70, int(cx)-34:int(cx)+34] = 1
    mask = ((gray < 118) & (alpha > 200) & (roi > 0)).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, connectivity=8)
    best = None
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        score = area - 14 * abs(cent[i][0] - cx) - (60 if h > 26 else 0)
        if 15 <= area <= 900 and w >= 14 and abs(cent[i][0]-cx) < 26:
            if best is None or score > best.get('score', -1e9):
                best = dict(x=int(x), y=int(y), w=int(w), h=int(h), area=int(area),
                            cx=float(cent[i][0]), cy=float(cent[i][1]), score=score)
            if False:
                best = dict(x=int(x), y=int(y), w=int(w), h=int(h), area=int(area),
                            cx=float(cent[i][0]), cy=float(cent[i][1]))
    return best

def ellipse_alpha(shape, cx, cy, rx, ry, feather=6):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    a = np.clip((1.0 - np.sqrt(d)) * (min(rx, ry) / feather) + 0.5, 0, 1)
    return (a * 255).astype(np.uint8)

def color_segment(img, alpha, hsv_lo, hsv_hi, y0=0, y1=512, x0=0, x1=512,
                  min_px=1500):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    m = cv2.inRange(hsv, np.array(hsv_lo), np.array(hsv_hi))
    m[:y0] = 0; m[y1:] = 0; m[:, :x0] = 0; m[:, x1:] = 0
    m[alpha < 200] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    # keep largest components (accessory may be 2 ear cups + band)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 0).astype(np.uint8), 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i][4] >= min_px:
            keep[lab == i] = 255
    return keep

def feather_mask(m, erode=1, blur=1.2):
    # interior stays 255 (rest composite exact); feather only outward
    dil = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
    soft = cv2.GaussianBlur(dil, (0, 0), blur)
    return np.maximum(m, soft)

def inpaint(img, mask, radius=7):
    bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, mask, radius, cv2.INPAINT_TELEA)
    return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)

def column_fill(img, mask):
    """Fill masked area by per-column linear interpolation between hole edges
    (body shading is mostly vertical) + gentle blur inside hole."""
    out = img.astype(np.float32).copy()
    h, w = mask.shape
    for x in range(w):
        col = mask[:, x] > 0
        if not col.any():
            continue
        # fill each contiguous run separately (disjoint parts in one column)
        d = np.diff(np.concatenate([[0], col.view(np.int8), [0]]))
        starts = np.where(d == 1)[0]; ends = np.where(d == -1)[0] - 1
        for y0, y1 in zip(starts, ends):
            top = out[max(y0 - 3, 0), x]
            bot = out[min(y1 + 3, h - 1), x]
            t = (np.arange(y0, y1 + 1) - y0 + 1) / (y1 - y0 + 2)
            out[y0:y1 + 1, x] = top[None, :] * (1 - t[:, None]) + bot[None, :] * t[:, None]
    blurred = cv2.GaussianBlur(out, (0, 0), 2.0)
    m = (mask > 0)[..., None]
    return np.where(m, blurred, out).astype(np.uint8)

def save_rgba(path, rgb, alpha):
    rgb = rgb.copy(); rgb[alpha == 0] = 0  # transparent RGB noise kills PNG size
    Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), 'RGBA').save(path, optimize=True)

CONFIGS = {
    # 00 Jarvis 本体: source is 380x391 (not 512 family sheet). No accessory
    # (gold dots / blue rim stay in base); fit_h scales+pads onto the 512
    # canvas in run(). 00 is never selectable for employees (backend 422,
    # frontend AVATARS 01-14 only); it is bound to Jarvis itself as rig-00.
    '00': dict(src='jarvis-family-00-jarvis.png', name='贾维斯本体',
               accessory=None, eye_patch_scale=1.9, fit_h=460, alpha='flat'),
    '01': dict(src='jarvis-family-01.png', name='智者围巾',
               accessory=dict(hsv_lo=[8, 125, 80], hsv_hi=[32, 255, 255], y0=225, y1=512),
               eye_patch_scale=1.55),   # inside glasses ring
    '02': dict(src='jarvis-family-02.png', name='耳机工程师',
               accessory=dict(hsv_lo=[82, 45, 40], hsv_hi=[98, 255, 255], y0=0, y1=330),
               eye_patch_scale=1.9),
    # 03-14: HSV bands from measured hue histograms inside the GrabCut
    # silhouette (sat>55, per y-band), 2026-12-16 realfix-E batch.
    '03': dict(src='jarvis-family-03.png', name='蝴蝶结伙伴',
               accessory=dict(hsv_lo=[0, 70, 120], hsv_hi=[14, 255, 255], y0=0, y1=210),
               eye_patch_scale=1.9),
    '04': dict(src='jarvis-family-04.png', name='星徽队长',
               accessory=dict(hsv_lo=[98, 45, 30], hsv_hi=[122, 255, 175], y0=0, y1=200),
               eye_patch_scale=1.9),
    '05': dict(src='jarvis-family-05.png', name='新芽研究员',
               accessory=dict(hsv_lo=[28, 45, 40], hsv_hi=[75, 255, 255], y0=0, y1=420),
               eye_patch_scale=1.9),
    '06': dict(src='jarvis-family-06.png', name='贝雷画家',
               accessory=dict(hsv_lo=[122, 28, 60], hsv_hi=[160, 255, 255], y0=0, y1=210),
               eye_patch_scale=1.9),
    '07': dict(src='jarvis-family-07.png', name='怀表财务',
               accessory=dict(hsv_lo=[95, 55, 80], hsv_hi=[112, 255, 255],
                              y0=270, y1=400, x0=170, x1=342),
               eye_patch_scale=1.9),
    '08': dict(src='jarvis-family-08.png', name='探险斥候',
               accessory=dict(hsv_lo=[5, 55, 60], hsv_hi=[32, 255, 255], y0=0, y1=230),
               eye_patch_scale=1.9),
    '09': dict(src='jarvis-family-09.png', name='耳罩歌者',
               accessory=dict(hsv_lo=[135, 30, 40], hsv_hi=[172, 255, 255], y0=0, y1=340),
               eye_patch_scale=1.9),
    '10': dict(src='jarvis-family-10.png', name='遮阳运营',
               accessory=dict(hsv_lo=[28, 25, 50], hsv_hi=[75, 160, 255], y0=0, y1=210),
               eye_patch_scale=1.9),
    # 11 pearl hairpiece is near-white/low-sat: no reliable HSV band, the
    # accessory layer degrades to empty (stays in base, no spring lag).
    '11': dict(src='jarvis-family-11.png', name='珍珠守护',
               accessory=None, eye_patch_scale=1.9),
    '12': dict(src='jarvis-family-12.png', name='工匠伙伴',
               accessory=dict(hsv_lo=[0, 0, 0], hsv_hi=[179, 80, 140],
                              y0=0, y1=200, x0=130, x1=382),
               eye_patch_scale=1.9),
    # 13 transparent helmet cannot be segmented; only the teal rocket badge
    # is layered (gold star + helmet stay in base).
    '13': dict(src='jarvis-family-13.png', name='星际领航',
               accessory=dict(hsv_lo=[85, 60, 40], hsv_hi=[99, 255, 255],
                              y0=330, y1=470, x0=270, x1=430, min_px=400),
               eye_patch_scale=1.9),
    '14': dict(src='jarvis-family-14.png', name='晨光厨师',
               accessory=dict(hsv_lo=[0, 38, 100], hsv_hi=[14, 255, 255], y0=288, y1=440),
               eye_patch_scale=1.9),
}

def run(key, src_dir, out_dir):
    cfg = CONFIGS[key]
    pil = Image.open(f'{src_dir}/{cfg["src"]}').convert('RGB')
    if cfg.get('fit_h') and pil.size != (512, 512):
        # Non-512 source (00 本体 380x391): scale to fit_h, pad to 512x512
        # with the border-median backdrop colour so GrabCut sees the same
        # flat backdrop as the family sheets. No redraw, uniform scale only.
        w0, h0 = pil.size
        nw = round(w0 * cfg['fit_h'] / h0)
        pil = pil.resize((nw, cfg['fit_h']), Image.LANCZOS)
        arr = np.array(pil)
        border = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])
        bg = tuple(int(v) for v in np.median(border, axis=0))
        canvas = Image.new('RGB', (512, 512), bg)
        canvas.paste(pil, ((512 - nw) // 2, (512 - cfg['fit_h']) // 2))
        pil = canvas
    img = np.array(pil)
    alpha = flat_bg_alpha(img) if cfg.get('alpha') == 'flat' else bg_alpha(img)[0]
    eyes, gray = dark_blobs(img, alpha)
    assert len(eyes) == 2, f'{key} eyes={eyes}'
    mouth = find_mouth(gray, alpha, eyes)
    assert mouth, f'{key} mouth not found'
    acc_cfg = cfg['accessory']
    if acc_cfg is None:
        acc_mask = np.zeros(alpha.shape, np.uint8)
    else:
        acc_mask = color_segment(img, alpha, acc_cfg['hsv_lo'], acc_cfg['hsv_hi'],
                                 acc_cfg['y0'], acc_cfg['y1'],
                                 acc_cfg.get('x0', 0), acc_cfg.get('x1', 512),
                                 acc_cfg.get('min_px', 1500))
    # eye/mouth patch alphas
    patches = {}
    hole = np.zeros(alpha.shape, np.uint8)
    feat = ((gray < 130) & (alpha > 200)).astype(np.uint8)
    feat[:110] = 0; feat[340:] = 0; feat[:, :90] = 0; feat[:, 422:] = 0
    for side, e in zip(['eyeL', 'eyeR'], eyes):
        rx = e['w'] * cfg['eye_patch_scale'] / 2 + 7
        ry = e['h'] * cfg['eye_patch_scale'] / 2 + 7
        pa = ellipse_alpha(alpha.shape, e['cx'], e['cy'], rx, ry)
        patches[side] = (pa, e, rx, ry)
    mrx, mry = mouth['w'] / 2 + 13, mouth['h'] / 2 + 11
    mpa = ellipse_alpha(alpha.shape, mouth['cx'], mouth['cy'], mrx, mry)
    patch_zone = np.zeros(alpha.shape, np.uint8)
    for pa, e, rx, ry in patches.values():
        patch_zone[pa > 8] = 255
    patch_zone[mpa > 8] = 255
    fill_mask = patch_zone.copy()
    fill_mask[cv2.dilate(acc_mask, np.ones((5, 5), np.uint8), 2) > 0] = 255
    base_rgb = column_fill(img, fill_mask)
    # horizontal smoothing inside fill to kill vertical streaks
    smooth = cv2.GaussianBlur(base_rgb, (0, 0), sigmaX=9, sigmaY=2.5)
    m = (fill_mask > 0)[..., None]
    base_rgb = np.where(m, smooth, base_rgb).astype(np.uint8)
    import os
    os.makedirs(out_dir, exist_ok=True)
    save_rgba(f'{out_dir}/base.png', base_rgb, alpha)
    save_rgba(f'{out_dir}/accessory.png', img, np.minimum(feather_mask(acc_mask), alpha))
    meta = dict(key=key, name=cfg['name'], src=cfg['src'], landmarks={})
    for side, (pa, e, rx, ry) in patches.items():
        save_rgba(f'{out_dir}/{side}.png', img, np.minimum(pa, alpha))
        meta['landmarks'][side] = dict(cx=e['cx']/512, cy=e['cy']/512, rx=rx/512, ry=ry/512,
                                       bbox=[e['x'], e['y'], e['w'], e['h']])
    save_rgba(f'{out_dir}/mouth.png', img, np.minimum(mpa, alpha))
    meta['landmarks']['mouth'] = dict(cx=mouth['cx']/512, cy=mouth['cy']/512,
                                      rx=mrx/512, ry=mry/512,
                                      bbox=[mouth['x'], mouth['y'], mouth['w'], mouth['h']])
    meta['layer_bbox'] = {}
    for layer in ['base', 'accessory', 'eyeL', 'eyeR', 'mouth']:
        la = np.array(Image.open(f'{out_dir}/{layer}.png'))[:, :, 3]
        lys, lxs = np.where(la > 4)
        meta['layer_bbox'][layer] = ([int(lxs.min()), int(lys.min()),
                                      int(lxs.max()) + 1, int(lys.max()) + 1]
                                     if len(lxs) else [0, 0, 0, 0])
    ys, xs = np.where(alpha > 128)
    meta['silhouette'] = dict(x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max()))
    meta['accessory_px'] = int((acc_mask > 0).sum())
    # rest composite check vs original cutout
    comp = base_rgb.astype(np.float32)
    for layer in ['accessory', 'eyeL', 'eyeR', 'mouth']:
        la = np.array(Image.open(f'{out_dir}/{layer}.png'))[:, :, 3:4].astype(np.float32) / 255
        comp = img.astype(np.float32) * la + comp * (1 - la)
    inside = alpha > 240
    diff = np.abs(comp - img.astype(np.float32)).max(axis=2)
    meta['rest_diff'] = dict(mean_inside=float(diff[inside].mean()),
                             pct_gt10=float((diff[inside] > 10).mean() * 100),
                             pct_gt30=float((diff[inside] > 30).mean() * 100))
    json.dump(meta, open(f'{out_dir}/rig.json', 'w'), ensure_ascii=False, indent=1)
    print(key, cfg['name'], 'eyes', [(round(e['cx']), round(e['cy'])) for e in eyes],
          'mouth', (round(mouth['cx']), round(mouth['cy'])),
          'acc_px', meta['accessory_px'], 'rest', meta['rest_diff'],
          'sil', meta['silhouette'])
    return meta

if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else '/home/hatch/workspace/jarvis-avatar-studio/assets'
    out = sys.argv[2] if len(sys.argv) > 2 else '/home/hatch/workspace/jarvis-living-rig/assets'
    keys = sys.argv[3].split(',') if len(sys.argv) > 3 else list(CONFIGS)
    for k in keys:
        run(k, src, f'{out}/rig-{k}')
