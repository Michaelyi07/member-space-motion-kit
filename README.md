# MemberSpace 动态模板套装（竖版短视频封面 / 3s 片头 / 5s 片尾）

品牌化、可复用的竖版短视频模板套装：3 种封面版式（1080×1920）、3 秒片头、5 秒片尾、
两款字幕条、横版 1920×1080 适配。所有文字可修改（一处配置全片生效），附 H.264 30 fps MP4
与带透明通道的 ProRes 4444 MOV。

## 目录结构

```
covers/        3 种封面版式 SVG 源文件（分层、文字为 <text> 可编辑）+ 1080x1920 PNG 示例 + 安全区标注图
render/        可编辑渲染工程（Python）：text_config.json 变量表 + render_kit.py + 字幕样例脚本
fonts/         Noto Sans SC Bold/Medium（SIL OFL 1.1 随附，见 LICENSE-fonts.md）
video/portrait/    竖版 1080x1920：片头/片尾 MP4 + 透明 MOV
video/landscape/   横版 1920x1080：片头/片尾 MP4 + 透明 MOV
subtitles/     字幕条样式规范 + 4 张样例图（竖/横 × 主/强调）
evidence/      验证记录：ffprobe 原始输出 + 媒体信息截图 + 8 张透明叠加截图（浅/深底 × 竖/横 × 片头/片尾）
tools/         check_manifest.py 机械自检（逐闸 PASS/FAIL）
```

## 如何修改文字（可编辑性）

1. 打开 `render/text_config.json` —— 产品名/系列名/期数/CTA/二维码标签/下期预告/字幕文案/颜色/字号全部在此；
2. 改完后重跑导出（示例改为第 2 期）：
   ```
   python render/render_kit.py --kind intro --orientation portrait  --outdir video/portrait
   python render/render_kit.py --kind intro --orientation landscape --outdir video/landscape
   python render/render_kit.py --kind outro --orientation portrait  --outdir video/portrait
   python render/render_kit.py --kind outro --orientation landscape --outdir video/landscape
   ```
   重跑后 ffprobe 时长/帧率不变（时长由帧数常量 N_INTRO=90 / N_OUTRO=150 @30fps 决定）；
   字体在仓库 `fonts/` 内随附，路径相对解析，无需系统安装；
3. 封面：直接编辑 `covers/*.svg` 的 `<text>` 元素（系列名/期数/标题/数字），重新导出 PNG。

依赖：Python 3.8+ 与 Pillow（`pip install pillow`）；ffmpeg/ffprobe（含 libx264 与 prores_ks
编码器，推荐 gyan.dev full 构建；本仓库验证记录所用版本见下）。

## 交付物与验收对照（订单验收标准逐条）

| 验收标准 | 交付物 | 验证方法 |
|---|---|---|
| 1. 3 种封面标题位于上下各 15% 遮挡区之外（附安全区标注图） | covers/ 3 SVG+3 PNG + safe_zone_annotation | `tools/check_manifest.py` 闸 G1（SVG text y ∈ [288,1632] 机械断言） |
| 2. 片头 3s / 片尾 5s，MP4 30 fps（附媒体信息截图） | video/ 4 条 MP4 + evidence/media_info_screenshot.png + ffprobe_media_info.txt | ffprobe 实测：intro=3.000s/90帧、outro=5.000s/150帧、30/1 fps |
| 3. 透明 MOV 叠加任意视频背景透明（附叠加截图） | 4 条 *_alpha.mov（ProRes 4444, yuva444p12le）+ evidence/overlay_*.png（8 张） | 浅底 #E8E8E8 与深底 #101010 各自叠加抽帧，无残底板 |
| 4. 字幕 1080 宽字号 ≥48 px | subtitles/ 样式规范 + 4 张样例（竖 52/60px；横版归一化 51.8/59.6px） | `check_manifest.py` 闸 G2/G5 + 样例脚本内置归一化断言 |
| 5. 配乐授权 / 无真实肖像与品牌名 | 交付无音乐版本；ORIGINALITY.md 清单 | 全元素几何图形+剪影占位，逐文件核验 |

## 环境与版本（验证记录所用，真实命令原始输出见 evidence/）

- Windows Server 2016 x64；Python 3.13.12（Pillow 13.0.0）
- ffmpeg/ffprobe 9.1（gyan.dev full 构建；libx264 / prores_ks）
- 渲染逐帧 RGBA PNG → ffmpeg 编码；`evidence/media_info_screenshot.png` 为上述真实输出的可视化存档

## 机械自检

```
python tools/check_manifest.py
```

7 闸全过输出 `TOTAL: 7/7 gates PASS`（当前版本已随附通过记录 `evidence/check_manifest_run.txt`）。

## 已知说明

- 「二维码占位」为装饰性占位图案（不可扫，标注明示），替换为真实二维码即可；
- 透明 MOV 的白色文字在浅色底叠加时对比度低——白色元素为内容属性，叠加底色由剪辑场景决定；
- MOV 采用 ProRes 4444（专业剪辑 interchange 标准）故单文件 9–38 MB；MP4 体积极小；
- 不含配乐（订单允许 music-free 交付，规避第三方授权）。
