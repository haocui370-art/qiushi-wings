# 本地制作

从技能目录运行。工程和输出放在用户工作目录，命令里的 film 请换成实际项目路径。Python 3.11–3.13 可用，建议单独环境。只做分镜或初始化无需安装依赖。

```sh
python scripts/wings.py init film/project.json
python -m pip install -r scripts/requirements.txt
python scripts/wings.py check film/project.json
python scripts/wings.py render film/project.json film/draft.mp4 --width 640
python scripts/wings.py render film/project.json film/final.mp4
python scripts/wings.py verify film/final.mp4
```

init 写出素材表并列出每段基础时长。先根据分镜填好 JSON，再 check。所有相对路径以 JSON 所在目录为准。多段可指向同一个文件。默认导出 1920×1080，支持宽度 320、640、1280、1920。输出换新文件名。FFmpeg 由 imageio-ffmpeg 提供，渲染过程不下载素材。

- **shots** 每个键对应 [分镜表](cut.md) 的一段视频。file 为本地路径，start 为原片开始秒数，speed 为播放倍速。book 默认使用内置三维翻书，需 OpenGL 3.3。无图形环境时将 @book 换成实拍视频，实拍模式无需 moderngl。
- **动作** hero 与 gate 可填 hit 覆盖 start。hit 表示原片中动作达到峰值的秒数，分别对准成片第 701、830 帧。flash_start 可单独指定对应回闪的原片起点，默认从主镜内取。
- **取景** from 与 to 依次填归一化裁切中心 x、y 和等比放大倍率，左上角为原点。倍率 1 表示刚好铺满，超出边界会夹回画面。复杂运动先稳像、转正并预裁。
- **identity** 必需 seal 为正方形完整校徽，core 为同画布同位置的内部图案，name 为横排校名，motto 为横排校训。后三项可留 null。使用 8 位透明 PNG 或黑底白形灰度 PNG，脚本按轮廓反白。若规范须原色，改用批准的原色标识在剪辑软件合成。
- **轮廓转场** 同时提供 core 和 hero.matte。matte 为与 hero 同时间轴、宽高和帧率的黑底白主体视频，保留翼尖。脚本在第 701–710 帧插值两者的有符号距离场。无蒙版时采用叠化。
- **audio** 必需 file 指向可用的完整音乐，start 以秒计，speed 默认为 1。预留至少 34 × speed 秒，变速时多留半秒。pitch_ratio 默认为 1，gain_db 默认 −1。使用单条连续音轨，全片忽略实拍原声。
- **验证** verify 解码检查画幅、帧数、时间戳、编码、音频和黑场，并给出片尾相邻帧差与末端音量。它无法判定人声自然度、卡点准确度或使用授权。

以下是单个镜头的填法，替换 JSON 中的 hero 对象即可。

```json
{"file":"media/flight.mp4","hit":18.48,"speed":1.2,"from":[0.5,0.5,1.1],"to":[0.5,0.48,1.18],"matte":"media/flight_mask.mp4"}
```
