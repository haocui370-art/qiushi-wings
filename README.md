# 求是之翼 · Qiushi Wings

**用自己的校徽和校园实拍，剪一支 34 秒的校园短片。**

翻开的书页、仰拍的树杈、赛艇划开的双桨，都像一对展开的翅膀。画面正中的圆环慢慢闭合，直到最后一次展翼，观众才认出校徽里的求是鹰。

这套 Codex Skill 把《求是之翼》的分镜、剪辑节奏和合成脚本整理在一起。换一所学校，可以从校徽里找一个新形状。例如，拱门可以藏在廊窗、桥洞和水中的倒影里。

**[下载 Skill 压缩包](https://github.com/haocui370-art/qiushi-wings/releases/latest/download/qiushi-wings.zip)** · [查看分镜](references/cut.md) · [脚本使用说明](references/run.md)

## 用 Codex 开始

1. 在电脑上下载上面的 ZIP，解压后保留完整的 `qiushi-wings` 文件夹。
2. 在 Codex 中打开包含这个文件夹的目录，发送下面这段话。

> 请检查并安装当前目录里的 qiushi-wings Skill。我想给【学校名称】拍一条 34 秒横版短片。先看我提供的校徽，找出最有辨识度的轮廓，列出可以在校园里拍到的对应镜头、建议时长和拍摄角度。选片确认后再剪辑。

如果只想拿到分镜，提供校名和校徽就可以先开始。素材备齐后，可以继续发送下面的指令。

> 用 $qiushi-wings 检查这个素材文件夹，列出缺少的镜头。让圆环位置和大小固定，把压轴动作与校徽对齐，先导出 640 像素宽的预览，保留可编辑的工程配置。

## 做成片要准备什么

- **校徽**　正方形透明 PNG，或黑底白形的灰度 PNG。校名、校训可单独提供横排字图。内置脚本按轮廓反白。
- **视频**　自备校园实拍。模板默认用三维翻书开场，之后有 12 个实拍位置，可从同一条长视频截取多段。七次回闪复用前面的镜头。
- **音乐**　准备一段有权使用的连续音乐。原速至少 34 秒，变速时多留一点余量。
- **可选蒙版**　想让压轴动作逐渐变成徽记，请准备主体蒙版视频和校徽核心图案。没有蒙版时默认用叠化过渡。

## 直接运行脚本

在解压后的技能目录打开终端，建议使用独立的 Python 环境。

```sh
python scripts/wings.py init film/project.json
python -m pip install -r scripts/requirements.txt
```

按 [配置说明](references/run.md) 填写 `film/project.json`，检查素材后再渲染。

```sh
python scripts/wings.py check film/project.json
python scripts/wings.py render film/project.json film/preview.mp4 --width 640
python scripts/wings.py render film/project.json film/final.mp4
```

默认输出 1920×1080、30 fps、34 秒的 MP4。三维翻书需要 OpenGL 3.3，也可以把 `@book` 改成实拍开场的文件路径。完整时间线已在 320×180 下试跑。正式导出前请检查素材清晰度、转场和声音。

本项目为非官方创作工具。下载包不含原片、原曲、校徽、字体或第三方实拍。请按素材的授权范围使用和发布。
