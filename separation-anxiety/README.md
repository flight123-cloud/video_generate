# 早上入园，孩子抱腿哭怎么办？——3步温柔告别

面向幼儿园小班（3—4岁）家长的育儿短视频：水彩绘本风画面 + 幼儿园老师口吻旁白 + 原创八音盒配乐。
用 [Remotion](https://www.remotion.dev/)（React 写视频）制作，1920×1080 / 30fps / 约 107 秒。

成片：[`output/video.mp4`](output/video.mp4)　分镜脚本：[`script.md`](script.md)

## 代码流程

```
voiceover/lines.json ──► voiceover/generate.py ──► public/vo/*.mp3     （逐句配音，已裁掉首尾静音）
   （台词 + 音色）                               └─► src/timeline.json  （每句起止帧、每个镜头时长）
                                                          │
                              ┌───────────────────────────┤
                              ▼                           ▼
                     music/compose.py            src/GentleGoodbye.tsx ◄── scripts/update-fonts.py
                     （按镜头时间点编曲）          （画面、动画、字幕、混音）     （按用到的汉字下载字体子集）
                              │                           │                         │
                              ▼                           │                         ▼
                      public/music.wav ───────────────────┤               public/fonts/*.woff2
                                                          ▼
                                     remotion render ──► output/video.mp4
```

**核心思路：旁白决定时间线。** 每句台词先合成语音并测出时长，`generate.py` 据此算出每个镜头的长度和每句话的起始帧，写进 `src/timeline.json`。画面里的元素用 `cue(镜头, 台词id)` 在对应台词开口时出现，配乐也按同一份时间线编排，所以改台词后画面和音乐会自动对齐。

### 1. 配音 `voiceover/`
- `lines.json`：音色（默认 `zh-CN-XiaoxiaoNeural`，语速 -6%、音调 -3Hz）和每个镜头的逐句台词，台词 id（如 `a3`）会被画面代码引用。
- `generate.py`：用 [edge-tts](https://github.com/rany2/edge-tts) 合成到 `voiceover/raw/`，ffmpeg 裁掉首尾静音后放进 `public/vo/`，再写出 `src/timeline.json`。已存在的 raw 文件会复用，**改了某句台词要先删掉对应的 `raw/<id>.mp3`**。

### 2. 配乐 `music/compose.py`
纯 numpy 合成的原创摇篮曲（八音盒旋律 + 钢琴琶音 + 铺底和弦 + 混响），约 76 BPM。读取 `timeline.json`，按镜头分段：片头（F–Bb）→ 哭闹场景（转小调、变稀疏）→ 三个步骤与效果（F–C–Dm–Bb 主旋律逐渐丰满）→ 片尾回到主和弦。输出确定，可反复生成。

### 3. 字体 `scripts/update-fonts.py`
标题用站酷快乐体，正文用思源黑体（Noto Sans SC）。中文字体很大，这里只下载 `src/*.tsx` 里出现过的汉字，三个文件合计约 90KB。**改了屏幕上的中文后要重新运行**，否则新字会回退成系统字体。

### 4. 画面 `src/GentleGoodbye.tsx`
| 镜头 | 素材 | 内容 |
|---|---|---|
| 片头 | `5.webp` 虚化 | 标题 + 适用学段 |
| 场景 | `5.webp` 去饱和 | 8:20 校门口，抱腿哭 →「妈妈要迟到了！」→ 哭得更厉害 |
| 第一步 | `5.webp` | 抱三次：想念 / 喜欢 / 下午见，跟着旁白依次弹出 |
| 第二步 | `6.webp` | 台词填进原图的两个空白对话气泡；该说 / 不该说对比 |
| 第三步 | `7.webp` | 固定告别语 + 立刻转身 / 不回头 / 不犹豫 |
| 实际效果 | `7.webp` 虚化 | 约1周 / 挥手 / 40秒 |
| 片尾 | 纸张底 | 抱三次 · 说感受 · 给确定 |

通用组件：`Photo`（缓慢推拉，子元素与原图共用坐标，用来填气泡）、`Pop`（弹入）、`Card`、`StepHeader`；`Voice` 按时间线挂载每句配音；`Music` 在旁白期间自动把配乐从 0.62 压到 0.26。镜头之间用 `@remotion/transitions` 的 20 帧淡入淡出。

## 使用

需要 Node 18+、Python 3（`pip install numpy edge-tts`）、ffmpeg。

```bash
npm install
```
```bash
npm run studio
```
```bash
npm run render
```

改了台词或音色时，依次运行（也可以用 `npm run build` 一次跑完）：

```bash
npm run voice
```
```bash
npm run music
```
```bash
npm run fonts
```
```bash
npm run render
```

> 如果 Remotion 下载不了自带的浏览器，可以加 `--browser-executable=<Chrome/Chromium 路径>`。

## 说明
- 配音来自微软 Edge 朗读接口（edge-tts），商用授权不明确；正式商用建议换成 Azure 语音服务或真人录音，把音频按同样的 id 放进 `public/vo/` 并重新运行 `npm run voice` 计算时间线。
- 配乐由 `music/compose.py` 原创合成，无第三方版权。
