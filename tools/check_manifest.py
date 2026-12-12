# -*- coding: utf-8 -*-
"""机械自检：逐闸 PASS/FAIL 对应订单验收标准。用法: python tools/check_manifest.py
G3 直接 ffprobe 实际视频文件（不依赖 evidence 文本自证），并与 evidence 记录交叉核对。"""
import os, sys, json, re, glob, subprocess
import xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.chdir(ROOT)
cfg = json.load(open('render/text_config.json', encoding='utf-8'))
FFPROBE = os.environ.get('FFPROBE', 'E:/tools/ffmpeg-full/ffprobe.exe')

RESULTS = []
def gate(name, ok, detail):
    RESULTS.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

def probe(path):
    r = subprocess.run([FFPROBE, '-v', 'error', '-select_streams', 'v:0',
                        '-show_entries', 'stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames',
                        '-show_entries', 'format=duration,size', '-of', 'json', path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'ffprobe failed on {path}: {r.stderr[-300:]}')
    j = json.loads(r.stdout)
    st, fm = j['streams'][0], j['format']
    return st, fm

# G1 封面标题安全区: 3 封面 SVG 所有 <text> y ∈ [288, 1632]（标注图本身豁免）
cover_files = sorted(glob.glob('covers/cover_*_1080x1920.svg'))
assert len(cover_files) == 3, f'expect 3 covers, got {len(cover_files)}'
bad = []
for cf in cover_files:
    r = ET.parse(cf).getroot()
    for t in r.iter('{http://www.w3.org/2000/svg}text'):
        y = float(t.get('y'))
        if not (288 <= y <= 1632):
            bad.append(f'{cf}:{t.get("id")}@y={y}')
gate('G1 covers-title-safe-zone', len(bad) == 0,
     '3/3 covers, all text y in [288,1632]' if not bad else '; '.join(bad))

# G2 字幕字号 >= 48px @1080 宽（config 基准）+ 样例实测归一化断言由 make_subtitle_samples 产出
pxs = cfg['subtitle_px']
ok2 = all(v >= cfg['subtitle_min_px'] for v in pxs.values())
gate('G2 subtitle-px>=48', ok2,
     f"primary={pxs['primary']}px emphasis={pxs['emphasis']}px floor={cfg['subtitle_min_px']}px (samples carry normalized assertions)")

# G3 视频媒体信息: 直接 ffprobe 实际文件，并交叉核对 evidence 记录一致
V = {'portrait': (1080, 1920), 'landscape': (1920, 1080)}
expect = [('video/portrait/MemberSpace_Intro_1080x1920_v1_20261212.mp4', 3.0, 90, 'h264', 'portrait'),
          ('video/portrait/MemberSpace_Outro_1080x1920_v1_20261212.mp4', 5.0, 150, 'h264', 'portrait'),
          ('video/landscape/MemberSpace_Intro_1920x1080_v1_20261212.mp4', 3.0, 90, 'h264', 'landscape'),
          ('video/landscape/MemberSpace_Outro_1920x1080_v1_20261212.mp4', 5.0, 150, 'h264', 'landscape'),
          ('video/portrait/MemberSpace_Intro_1080x1920_v1_20261212_alpha.mov', 3.0, 90, 'prores', 'portrait'),
          ('video/portrait/MemberSpace_Outro_1080x1920_v1_20261212_alpha.mov', 5.0, 150, 'prores', 'portrait'),
          ('video/landscape/MemberSpace_Intro_1920x1080_v1_20261212_alpha.mov', 3.0, 90, 'prores', 'landscape'),
          ('video/landscape/MemberSpace_Outro_1920x1080_v1_20261212_alpha.mov', 5.0, 150, 'prores', 'landscape')]
errs = []
live = {}
for path, dur, frames, codec, orient in expect:
    if not os.path.exists(path):
        errs.append(f'{path}: missing'); continue
    st, fm = probe(path)
    live[path] = fm
    w, h = V[orient]
    if abs(float(fm['duration']) - dur) >= 0.01: errs.append(f'{path}: duration={fm["duration"]}')
    if st['r_frame_rate'] != '30/1': errs.append(f'{path}: fps={st["r_frame_rate"]}')
    if int(st['nb_frames']) != frames: errs.append(f'{path}: frames={st["nb_frames"]}')
    if st['codec_name'] != codec: errs.append(f'{path}: codec={st["codec_name"]}')
    if (st['width'], st['height']) != (w, h): errs.append(f'{path}: {st["width"]}x{st["height"]}')
    if path.endswith('.mov') and not st['pix_fmt'].startswith('yuva444'): errs.append(f'{path}: pix_fmt={st["pix_fmt"]}')
raw = open('evidence/ffprobe_media_info.txt', encoding='utf-8').read()
blocks = re.split(r'=== (.+?) ===', raw)[1:]
recorded = dict(zip(blocks[0::2], blocks[1::2]))
for path, fm in live.items():
    if path in recorded:
        rec = json.loads(recorded[path])['format']
        if abs(float(rec['duration']) - float(fm['duration'])) >= 0.01 or rec['size'] != fm['size']:
            errs.append(f'{path}: evidence record mismatch (recorded size={rec["size"]}, live={fm["size"]})')
    else:
        errs.append(f'{path}: not recorded in evidence/ffprobe_media_info.txt')
gate('G3 media-info-live', not errs,
     f'8/8 files probed live: 3s/90f + 5s/150f @30fps, alpha=yuva444, evidence cross-checked' if not errs else '; '.join(errs))

# G4 透明叠加证据: 浅/深底 × intro/outro × 竖/横 = 8 张
need_png = [f'evidence/overlay_{c}_{k}.png' for c in ('light', 'dark')
            for k in ('intro', 'outro', 'intro_land', 'outro_land')]
missing = [p for p in need_png if not os.path.exists(p) or os.path.getsize(p) == 0]
gate('G4 overlay-evidence', not missing, '8/8 overlay screenshots' if not missing else f'missing {missing}')

# G5 字幕样例 4 张（竖/横 × 主/强调），样例脚本内置归一化断言
subs = ['subtitles/subtitle_primary_sample_1080x1920.png', 'subtitles/subtitle_emphasis_sample_1080x1920.png',
        'subtitles/subtitle_primary_sample_1920x1080.png', 'subtitles/subtitle_emphasis_sample_1920x1080.png']
missing = [p for p in subs if not os.path.exists(p) or os.path.getsize(p) == 0]
gate('G5 subtitle-samples', not missing, '4/4 sample PNGs present' if not missing else f'missing {missing}')

# G6 脱敏: 平台名/工单号形态/本机路径（先剥离 hex 色值防纯数字色值误报）
FORBID = [('claw' + 'hunt', 'platform-name'),
          (re.compile(r'(?<![\w])26\d{2}(?![\dA-Za-z])'), 'pid-shaped-number'),
          (re.compile(r'[A-Za-z]:[/\\]tmp\b'), 'local-temp-path'),
          (re.compile(r'C:[/\\]Users'), 'local-user-path'),
          (re.compile(r'D:[/\\]WorkBuddy'), 'local-workspace-path')]
hits = []
scan_ext = ('.py', '.md', '.json', '.svg', '.txt')
scan_files = [p for p in glob.glob('**/*', recursive=True)
              if p.endswith(scan_ext) and os.path.isfile(p)]
for p in scan_files:
    try:
        txt = open(p, encoding='utf-8').read()
    except Exception:
        continue
    scan = re.sub(r'#[0-9a-fA-F]{3,8}\b', '', txt)
    for pat, label in FORBID:
        if isinstance(pat, str):
            if pat in scan.lower():
                hits.append(f'{p}:{label}')
        elif pat.search(scan):
            hits.append(f'{p}:{label}')
hits = [h for h in hits if not h.startswith('tools/check_manifest.py')]
gate('G6 desensitize', not hits, f'{len(scan_files)} text files scanned clean' if not hits else '; '.join(hits))

# G7 交付物清单完整性（订单【交付物】逐项）
manifest = [
    'covers/cover_big_title_1080x1920.svg', 'covers/cover_scene_1080x1920.svg',
    'covers/cover_numeric_1080x1920.svg', 'covers/safe_zone_annotation_1080x1920.svg',
    'covers/cover_big_title_1080x1920.png', 'covers/cover_scene_1080x1920.png',
    'covers/cover_numeric_1080x1920.png', 'covers/safe_zone_annotation_1080x1920.png',
    'render/render_kit.py', 'render/text_config.json', 'render/make_subtitle_samples.py',
    'fonts/NotoSansSC-Bold.otf', 'fonts/NotoSansSC-Medium.otf', 'LICENSE-fonts.md',
    'video/portrait/MemberSpace_Intro_1080x1920_v1_20261212.mp4',
    'video/portrait/MemberSpace_Outro_1080x1920_v1_20261212.mp4',
    'video/portrait/MemberSpace_Intro_1080x1920_v1_20261212_alpha.mov',
    'video/portrait/MemberSpace_Outro_1080x1920_v1_20261212_alpha.mov',
    'video/landscape/MemberSpace_Intro_1920x1080_v1_20261212.mp4',
    'video/landscape/MemberSpace_Outro_1920x1080_v1_20261212.mp4',
    'video/landscape/MemberSpace_Intro_1920x1080_v1_20261212_alpha.mov',
    'video/landscape/MemberSpace_Outro_1920x1080_v1_20261212_alpha.mov',
    'subtitles/subtitle_styles.md', 'subtitles/subtitle_primary_sample_1080x1920.png',
    'subtitles/subtitle_emphasis_sample_1080x1920.png',
    'subtitles/subtitle_primary_sample_1920x1080.png', 'subtitles/subtitle_emphasis_sample_1920x1080.png',
    'evidence/ffprobe_media_info.txt', 'evidence/media_info_screenshot.png',
    'README.md', 'ORIGINALITY.md',
]
missing = [p for p in manifest if not os.path.exists(p) or os.path.getsize(p) == 0]
gate('G7 deliverable-manifest', not missing, f'{len(manifest)}/{len(manifest)} files present' if not missing else f'missing {missing}')

fails = [r for r in RESULTS if not r[1]]
print(f"\nTOTAL: {len(RESULTS) - len(fails)}/{len(RESULTS)} gates PASS")
sys.exit(1 if fails else 0)
