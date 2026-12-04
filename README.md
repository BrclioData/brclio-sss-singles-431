# 431 首精选儿歌单曲

每首有一份音频原件和一份带声 MP4。用 [按歌名查找音频和视频](songs.md) 可以直接打开文件。431 首中包含 6 首同一作品的加长版，已剔除多首歌拼接的合集。

| 内容 | 数量 | 存放位置 |
| --- | ---: | --- |
| 音频原件 | 431 | [作品目录](originals/)中每首对应的 `audio.webm` 或 `audio.m4a` |
| 视频原件 | 409 | 同一首歌的文件夹中的 `video.mp4` |
| 较大的视频原件 | 22 | [本仓库的 Release](https://github.com/BrclioData/brclio-sss-singles-431/releases/tag/originals-v1)，每首的文件夹也列出 MP4 下载链接 |

862 个媒体原件共 **12,804,058,426 字节**。Git 文件目录保存 9,873,874,696 字节，另有 2,930,183,730 字节在本仓库的 Release。下载 GitHub 的 ZIP 或克隆代码会得到目录中的原件，运行下方命令即可自动补齐 22 个视频。

## 播放和批量导入

[单曲播放主页](https://media.bornforthis.cn/) · [音频 JSON](https://media.bornforthis.cn/singles-audio.json) · [视频 JSON](https://media.bornforthis.cn/singles-video.json) · [配对 JSON](https://media.bornforthis.cn/tracks.json)

[按歌名查看播放直链](links.md) 或 [下载 CSV](https://media.bornforthis.cn/links.csv)。公开播放清单的 `playback_url` 是固定的 HTTPS 地址，`player_url` 可直接打开该曲目的播放器。站点直接提供 431 个音频和 409 个视频，另外 22 个视频的固定地址会转到本仓库的完整 MP4。在配对清单中可通过 `work_id` 关联两种媒体。

## GitHub 原件清单

- [音频来源 JSON](audio-sources.json) 和 [视频来源 JSON](video-sources.json) 各有 431 条，使用相同的 `work_id` 配对。
- [完整配对清单](catalog.json) 保留歌名、分类、格式、文件大小和 SHA-256。`download_url` 是从 GitHub 获取原件的地址，`path` 是该原件在构建成品中的路径。
- [其他平台部署交接](HANDOFF.md) 列出了全部 431 首、原 Vercel 的 412 首和其余 19 首的使用方式。

## 将这个仓库连接到自己的平台

在支持 Python 3.9 或更高版本的静态托管平台，选择本仓库的 `main` 分支，以仓库根目录为项目目录。构建命令使用 `python3 build.py`，发布目录填写 `dist`。构建通过公开 HTTPS 下载本仓库的 Release 附件，核对每个原件后生成静态网页、播放清单及媒体文件。构建环境须能访问 GitHub，并有足够空间容纳 12.805 GB 的媒体成品与源码。

| 构建范围 | 命令 | 媒体字节数 |
| --- | --- | ---: |
| 全部 431 首 | `python3 build.py` | 12,804,058,426 |
| 原 Vercel 批次 412 首 | `python3 build.py --selection vercel-412` | 9,901,899,322 |
| 其余 19 首 | `python3 build.py --selection overflow-19` | 2,902,159,104 |

本仓的 Vercel 配置使用 media.bornforthis.cn 作为正式入口。其他平台运行表中的默认命令会生成包含全部所选原件的可移植版本。部署后，打开站点首页即可查找并播放。将站点根目录下的 `singles-audio.json`、`singles-video.json` 或配对表 `tracks.json` 交给播放器。`playback_url` 相对于对应 JSON 的地址，用 `new URL(item.playback_url, feedUrl).href` 即可解析。在本机检查时，可在构建成功后运行 `python3 -m http.server --directory dist 8000`，打开浏览器访问 `http://localhost:8000/`。
