# 字幕条样式规范（Subtitle Bar Styles）

> 字号基准 = **1080 宽画面**。两款样式均 ≥ 48 px：主字幕 52 px / 强调字幕 60 px（1080 宽）。
> 横版 1920×1080 按宽度等比放大（×1920/1080≈1.78），**归一化到 1080 宽后仍 ≥48 px**
> （实测：主字幕 92px→归一 51.8px，强调字幕 106px→归一 59.6px，`make_subtitle_samples.py` 内置机械断言）。
> 条底边贴底部 15% 遮挡区上沿之上。

## 样式 1：主字幕（primary）

| 属性 | 1080×1920（竖版） | 1920×1080（横版） |
|---|---|---|
| 字号 | **52 px** | **92 px**（归一 51.8px） |
| 文字色 | #F5F6F8 | 同左 |
| 底条 | #101828 @82%，圆角 12 px，#F5F6F8 描边 2 px | 同左 |
| 内边距 | 水平 28 px / 垂直 18 px | ×1.78 |
| 条底边位置 | y=1616（遮挡区 1632 之上） | y=903（遮挡区 918 之上） |
| 样例 | `subtitle_primary_sample_1080x1920.png` | `subtitle_primary_sample_1920x1080.png` |

## 样式 2：强调字幕（emphasis）

| 属性 | 1080×1920（竖版） | 1920×1080（横版） |
|---|---|---|
| 字号 | **60 px** | **106 px**（归一 59.6px） |
| 文字色 | #FFFFFF | 同左 |
| 底条 | #E4572E @92%，圆角 12 px | 同左 |
| 样例 | `subtitle_emphasis_sample_1080x1920.png` | `subtitle_emphasis_sample_1920x1080.png` |

## 使用与修改

字号/颜色/文案全部在 `render/text_config.json`（`subtitle_px` 的值一律按 **1080 宽基准**填写；
`render_kit.draw_subtitle_bar` 按 `px × 画面宽/1080` 换算渲染）。
重跑 `python render/make_subtitle_samples.py` 再生成 4 张样例（内置归一化 ≥48px 机械断言）。
长句自动换行不缩字高：条宽随文字自适应，禁 auto-fit 缩字号。
