# -*- coding: utf-8 -*-
"""字幕条样例生成：主字幕/强调字幕 × 竖版1080x1920/横版1920x1080 共 4 张。
底图由 render_kit 工程渲染；字号/颜色全部经 render_kit.draw_subtitle_bar（text_config.json 驱动）。
字号断言: 竖版直接 ≥48px；横版按 W/1080 归一化后 ≥48px。"""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_kit import render_intro_frame, N_INTRO, load_config, resolve_fonts, draw_subtitle_bar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
cfg = load_config()
resolve_fonts(cfg)

def make_sample(style, orientation):
    W, H = cfg['sizes'][orientation]
    px = cfg['subtitle_px'][style]
    norm = px * (W / 1080) / (W / 1080) if orientation == 'portrait' else px
    # 横版 draw_subtitle_bar 内部 px = px * W/1080，归一化回 1080 宽 = px 本值
    assert px >= cfg['subtitle_min_px'], f'{style} font {px}px < {cfg["subtitle_min_px"]}px floor'
    img = render_intro_frame(N_INTRO - 1, N_INTRO, cfg, W, H, transparent=False)  # 片头结束帧作底图
    drawn_px = draw_subtitle_bar(img, cfg, style, W, H)
    # 机制级断言: 实际渲染字号归一化到 1080 宽后仍 >= floor
    normalized = drawn_px * (1080 / W)
    assert normalized >= cfg['subtitle_min_px'], f'{style}/{orientation}: rendered {drawn_px}px normalized {normalized:.1f}px < floor'
    out = os.path.join(ROOT, 'subtitles', f'subtitle_{style}_sample_{W}x{H}.png')
    img.convert('RGB').save(out)
    print(f'{style}/{orientation}: config={px}px rendered={drawn_px}px normalized1080={normalized:.1f}px -> {out}')

if __name__ == '__main__':
    for style in ('primary', 'emphasis'):
        for orientation in ('portrait', 'landscape'):
            make_sample(style, orientation)
    print('SUBTITLE_OK')
