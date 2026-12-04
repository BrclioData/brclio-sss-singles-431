# 将精选单曲发布到自己的平台

可将以下内容交给负责部署的 AI。先把“目标平台、账号、域名、发布范围”填好。

> 从公开仓库 [BrclioData/brclio-sss-singles-431](https://github.com/BrclioData/brclio-sss-singles-431) 的 main 分支，通过目标平台的 Git 集成发布。目标平台：____；账号：____；指定域名：____；发布范围：全部 431 首 / 其余 19 首 / 原 412 首。
>
> 源文件、目录和构建脚本都在这一个仓库。431 首已按作品 ID 配对，全部为单曲。409 个视频和 431 个音频直接在 Git 中，另外 22 个大视频在同一仓库的 originals-v1 Release，构建脚本会下载和校验。22 表示 GitHub 存放方式，19 表示早前留待其他平台的曲目。请根据发布范围选择曲目。
>
> 将构建环境设置为 Python 3.9 或以上。全量使用 `python3 build.py`，其余 19 首用 `python3 build.py --selection overflow-19`，原 412 首用 `python3 build.py --selection vercel-412`。发布 `dist/` 目录。全量包含 12.805 GB 媒体，412 首约 9.902 GB，其余 19 首约 2.902 GB；还要预留网页、JSON、构建磁盘及旧部署占用的空间。保持免费服务，先核对目标平台额度与允许的用途。
>
> 逐项验收网页、tracks.json、singles-audio.json、singles-video.json 和各媒体路径。核对每首的音视频、字节数、内容类型，以及视频的 HTTP Range 播放。按实际部署返回主页和两份 JSON 的最终 HTTPS 地址。
>
> 当前正式入口为 [精选单曲站点](https://media.bornforthis.cn/)。该站点的音频清单和视频清单分别为 `/singles-audio.json` 和 `/singles-video.json`，包含可直接使用的 HTTPS 地址。此前的 412 首与 19 首划分保存在 `baseline_vercel_selected`，仅供迁移选曲。新增站点可以独立部署，修改生产域名前请先记录当前解析及影响范围。
