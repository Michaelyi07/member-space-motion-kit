# -*- coding: utf-8 -*-
"""
可编辑渲染工程 —— 会员空间平台 片头(3s)/片尾(5s) 动态模板
所有文字/颜色/字号均来自 text_config.json（一处改全片生效）。
用法（帧序列默认写入 render/scratch/<kind>_<orientation>/，gitignore，不须传参）:
  python render_kit.py --kind intro --orientation portrait  --outdir ../video/portrait
  python render_kit.py --kind intro --orientation landscape --outdir ../video/landscape
  python render_kit.py --kind outro --orientation portrait  --outdir ../video/portrait
  python render_kit.py --kind outro --orientation landscape --outdir ../video/landscape
导出: MP4 (H.264 30fps, 带品牌底色) + MOV (ProRes 4444 straight alpha, 透明底)
"""
import os, sys, json, math, shutil, subprocess, argparse
sys.stdout.reconfigure(encoding='utf-8')
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FFMPEG = 'E:/tools/ffmpeg-full/ffmpeg.exe'
N_INTRO = 90   # 3s @ 30fps
N_OUTRO = 150  # 5s @ 30fps

def load_config():
    with open(os.path.join(HERE, 'text_config.json'), encoding='utf-8') as f:
        return json.load(f)

def resolve_fonts(cfg):
    """字体路径解析: 相对路径以本工程目录为基准; 文件不存在时报错并提示 fonts/ 随附字体。"""
    for k, p in cfg['fonts'].items():
        if not os.path.isabs(p) and not os.path.exists(p):
            cand = os.path.normpath(os.path.join(HERE, p))
            if os.path.exists(cand):
                cfg['fonts'][k] = cand
            else:
                raise FileNotFoundError(f'font not found: {k}={p} (repo ships fonts/ dir, check cwd)')

def hex_rgb(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3

def font(cfg, key, size):
    return ImageFont.truetype(cfg['fonts'][key], size)

def center_text(d, xy_y, text, f, fill, W):
    bbox = d.textbbox((0, 0), text, font=f)
    tw = bbox[2] - bbox[0]
    d.text((W / 2 - tw / 2, xy_y), text, font=f, fill=fill)

def draw_silhouette(d, cx, cy, s, color):
    """抽象人物剪影占位（头+肩），s=缩放"""
    d.ellipse([cx - 90*s, cy - 260*s, cx + 90*s, cy - 80*s], fill=color)
    d.pieslice([cx - 200*s, cy - 60*s, cx + 200*s, cy + 320*s], 180, 360, fill=color)

def draw_qr_placeholder(d, x0, y0, size, color, label_f=None):
    """二维码占位：三个定位角 + 网格点，中央标签「二维码占位」，非可扫占位符"""
    cell = size // 21
    for (gx, gy) in [(0, 0), (14, 0), (0, 14)]:
        px, py = x0 + gx * cell, y0 + gy * cell
        d.rectangle([px, py, px + 7 * cell, py + 7 * cell], outline=color, width=max(2, cell // 2))
        d.rectangle([px + 2 * cell, py + 2 * cell, px + 5 * cell, py + 5 * cell], fill=color)
    import random
    rng = random.Random(2026)
    for i in range(21):
        for j in range(21):
            if (i < 8 and j < 8) or (i > 12 and j < 8) or (i < 8 and j > 12):
                continue
            if rng.random() < 0.35:
                d.rectangle([x0 + i * cell, y0 + j * cell,
                             x0 + i * cell + cell - 1, y0 + j * cell + cell - 1], fill=color)

# ---------- 片头 3s ----------
def render_intro_frame(i, N, cfg, W, H, transparent):
    colors = cfg['colors']
    BG = hex_rgb(colors['bg'])
    ACCENT = hex_rgb(colors['accent'])
    WHITE = hex_rgb(colors['text'])
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0) if transparent else BG)
    d = ImageDraw.Draw(img)
    S = H / 1920  # 纵向布局基准（横版时以高度为基准等比）

    cy_circle = int(700 * S)
    c = ease_out(i / 12)
    r = int(140 * S * c)
    if r > 0:
        d.ellipse([W/2 - r, cy_circle - r, W/2 + r, cy_circle + r], fill=ACCENT)

    b = ease_out((i - 6) / 15)
    bw = int(320 * S * b)
    y1, y2 = int(880 * S), int(940 * S)
    if bw > 0:
        d.rectangle([W/2 - 160*S, y1, W/2 - 160*S + bw, y1 + int(20*S)], fill=WHITE)
        d.rectangle([W/2 + 160*S - bw, y2, W/2 + 160*S, y2 + int(20*S)], fill=ACCENT)

    # 3) title fades+rises (0.4-1.2s), then dims in the last second so the series name carries the end frame
    tt = ease_out((i - 12) / 24)
    dim = 0.45 * ease_out((i - 60) / 30)
    if tt > 0:
        a = int(255 * tt * (1 - dim))
        ty = int((1050 + 40 * (1 - tt)) * S)
        f = font(cfg, 'bold', int(96 * S))
        center_text(d, ty, cfg['product_title'], f, (245, 246, 248, a), W)

    st = ease_out((i - 48) / 21)
    if st > 0:
        a2 = int(255 * st)
        series = f"{cfg['series_name']} · {cfg['episode']}"
        f = font(cfg, 'medium', int(56 * S))
        center_text(d, int(1280 * S), series, f, (ACCENT[0], ACCENT[1], ACCENT[2], a2), W)
    return img

# ---------- 片尾 5s ----------
def render_outro_frame(i, N, cfg, W, H, transparent):
    colors = cfg['colors']
    BG = hex_rgb(colors['bg'])
    ACCENT = hex_rgb(colors['accent'])
    WHITE = hex_rgb(colors['text'])
    MUTED = hex_rgb(colors['muted'])
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0) if transparent else BG)
    d = ImageDraw.Draw(img)
    S = H / 1920

    # 1) 品牌名淡入 (0-0.6s)
    t1 = ease_out(i / 18)
    if t1 > 0:
        a = int(255 * t1)
        f = font(cfg, 'bold', int(72 * S))
        center_text(d, int(360 * S), cfg['product_title'], f, (245, 246, 248, a), W)

    # 2) CTA + 二维码占位 (0.5s-2.5s)
    t2 = ease_out((i - 15) / 24)
    if t2 > 0:
        a = int(255 * t2)
        qs = int(360 * S * (0.9 + 0.1 * t2))
        qx = W/2 - qs/2
        qy = int(640 * S)
        draw_qr_placeholder(d, int(qx), qy, qs, (ACCENT[0], ACCENT[1], ACCENT[2], a))
        f_cta = font(cfg, 'bold', int(64 * S))
        center_text(d, qy + qs + int(60 * S), cfg['outro_cta'], f_cta, (245, 246, 248, a), W)
        f_ph = font(cfg, 'medium', int(36 * S))
        center_text(d, qy - int(60 * S), cfg['qr_label'], f_ph, (138, 147, 166, a), W)

    # 3) 下期预告文字位 (2.5s-3.5s)
    t3 = ease_out((i - 75) / 24)
    if t3 > 0:
        a = int(255 * t3)
        y = int(1420 * S)
        d.rectangle([W/2 - int(200*S), y, W/2 + int(200*S), y + int(4*S)], fill=(ACCENT[0], ACCENT[1], ACCENT[2], a))
        f_lb = font(cfg, 'medium', int(44 * S))
        center_text(d, y + int(28 * S), cfg['outro_next_label'], f_lb, (138, 147, 166, a), W)
        f_nt = font(cfg, 'bold', int(54 * S))
        center_text(d, y + int(110 * S), cfg['outro_next_title'], f_nt, (245, 246, 248, a), W)
    return img

# ---------- 字幕条 ----------
def draw_subtitle_bar(img, cfg, style, W, H):
    """在画面上叠加字幕条。字号基准=画面宽度: px@1080宽 × (W/1080)，保证任意宽度下
    归一化到 1080 宽后仍 ≥48px（横版 1920 宽按同一相对比例放大）。颜色全部来自 text_config.json。"""
    sc = cfg['subtitle_colors']
    d = ImageDraw.Draw(img)
    SW = W / 1080
    text = cfg['subtitle_primary'] if style == 'primary' else cfg['subtitle_emphasis']
    px = int(cfg['subtitle_px'][style] * SW)
    f = ImageFont.truetype(cfg['fonts']['bold'], px)
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = int(28 * SW), int(18 * SW)
    bar_h = th + 2 * pad_y
    bar_w = tw + 2 * pad_x
    occl_bottom = int(H * (1 - cfg['safe_zone_ratio'])) if W < H else int(H * (1 - cfg['safe_zone_ratio']))
    bar_bottom = occl_bottom - int(16 * SW)   # 底边贴底部遮挡区上沿之上
    y = bar_bottom - bar_h
    x = W / 2 - bar_w / 2
    if style == 'primary':
        d.rounded_rectangle([x, y, x + bar_w, y + bar_h], radius=int(12 * SW),
                            fill=hex_rgb(sc['primary_bar'], int(255 * sc['primary_bar_alpha'])),
                            outline=hex_rgb(sc['primary_border']), width=2)
        d.text((x + pad_x, y + pad_y - bbox[1]), text, font=f, fill=hex_rgb(sc['primary_text']))
    else:
        d.rounded_rectangle([x, y, x + bar_w, y + bar_h], radius=int(12 * SW),
                            fill=hex_rgb(sc['emphasis_bar'], int(255 * sc['emphasis_bar_alpha'])))
        d.text((x + pad_x, y + pad_y - bbox[1]), text, font=f, fill=hex_rgb(sc['emphasis_text']))
    return px

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kind', choices=['intro', 'outro'], required=True)
    ap.add_argument('--orientation', choices=['portrait', 'landscape'], required=True)
    ap.add_argument('--outdir', required=True)
    ap.add_argument('--frames', default=None,
                    help='帧序列目录（默认 render/scratch/<kind>_<orient>，gitignore）')
    ap.add_argument('--config', default=os.path.join(HERE, 'text_config.json'))
    ap.add_argument('--ffmpeg', default=FFMPEG)
    ap.add_argument('--skip-encode', action='store_true')
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding='utf-8')) if os.path.isabs(args.config) or os.path.exists(args.config) else load_config()
    resolve_fonts(cfg)
    W, H = cfg['sizes'][args.orientation]
    FPS = cfg['fps']
    N = N_INTRO if args.kind == "intro" else N_OUTRO
    render_fn = render_intro_frame if args.kind == 'intro' else render_outro_frame

    if args.frames is None:
        args.frames = os.path.join(HERE, 'scratch', f'{args.kind}_{args.orientation}')

    for mode, sub in [('flat', 'flat'), ('alpha', 'alpha')]:
        p = os.path.join(args.frames, sub)
        os.makedirs(p, exist_ok=True)
        for i in range(N):
            img = render_fn(i, N, cfg, W, H, transparent=(mode == 'alpha'))
            img.save(os.path.join(p, f'f_{i:04d}.png'))
    print(f'frames done: {args.kind}/{args.orientation} N={N} {W}x{H}@{FPS}')

    if args.skip_encode:
        return

    os.makedirs(args.outdir, exist_ok=True)
    date = '20261212'
    size_tag = f'{W}x{H}'
    kind_cap = args.kind.capitalize()
    base = f'MemberSpace_{kind_cap}_{size_tag}_v1_{date}'
    ff = args.ffmpeg
    def enc(src, dst, extra):
        cmd = [ff, '-y', '-framerate', str(FPS), '-i', os.path.join(src, 'f_%04d.png')] + extra + [dst]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print('ENCODE FAIL', dst, r.stderr[-800:]); sys.exit(1)
    mp4 = os.path.join(args.outdir, base + '.mp4')
    mov = os.path.join(args.outdir, base + '_alpha.mov')
    enc(os.path.join(args.frames, 'flat'), mp4,
        ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-an'])
    enc(os.path.join(args.frames, 'alpha'), mov,
        ['-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-r', str(FPS), '-an'])
    print('encoded:', mp4, '|', mov)

if __name__ == '__main__':
    main()
