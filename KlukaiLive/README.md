# 钢铁泪滴 · H416 ｜ Klukai Live 2.2.0

本版适用于 Minecraft 1.20.1、Forge 47.4.29 和 `tacz-forge-1.20.1-1.2.0-hotfix.jar`。TaCZ 枪械 ID 为 `klukailive:h416_steel`。钢铁泪滴有独立的索引、枪械属性、配方、背包图标和显示配置。默认 HK416D 仍然可以单独获取。

## 在游戏中使用

启动已安装这两个文件的「鱼潮暗涌」实例。进入创造模式后搜索「钢铁泪滴」，或在 TaCZ 枪械工作台的步枪分类里找到它。已有的普通 HK416D 会继续保留原有外观。

| 文件 | 相对于实例根目录的安装位置 | 用途 |
|---|---|---|
| `Klukai-H416-Steel-2.2.0.zip` | `tacz/`，保持压缩 | 提供独立枪械、配方、视角和动作配置 |
| `klukai-live-2.2.0-mc1.20.1-tacz1.2.0-hotfix.jar` | `mods/` | 在客户端绘制网格、手臂、动态屏幕和准星 |

手动安装时先退出游戏。保留原版 TaCZ 和默认枪包。请勿混用旧版 Klukai Live 1.x 或旧的 HK416D 覆盖资源包。联机时服务器和客户端都需要相同的枪包，渲染 JAR 安装在客户端。卸载前请先处理存档中的这把枪。

- 工作台配方沿用 HK416D，消耗 64 个铁锭、16 个金锭和 8 个石英。弹药是 `tacz:556x45`。外观为弹鼓，容量沿用默认 30 发。
- 镜具和其他外观配件固定。装弹时检视可看到平板通话，完全空仓时检视可看到枪机动作。射击、换弹和两个检视动作均保留简化手臂。
- 查错时在 `logs/latest.log` 搜索 `Klukai Live registered` 和 `Loaded klukailive:h416_steel v6`。前者表示模型类型已注册，后者表示已读取网格。如果列表里没有新枪，请先核对 ZIP 所在实例、枪包路径以及是否启用。如果看到 `Model unavailable`，请核对 JAR 和 TaCZ 版本。

## 按参考视频调整的动作

- [开火](dist/H416-fire.mp4)在腰射时保留 0.48° 的短促上扬和轻微后移。开镜到位时改为绕红色箭头尖端旋转 0.068°，取消原先叠加的根骨、相机和约束动画。瞄准进度从 92.5% 到 99% 之间逐步校正镜筒与箭头的中心，连射只取最近一次脉冲。枪机仍会往复。保留 TaCZ 原有的视线后坐力、散布和弹道，准星在屏幕中的跳动与游戏视线转动分别计算。
- [换弹](dist/H416-reload.mp4)对应参考视频约 2.90–5.30 秒。左手取下弹鼓，枪身向右抬高，弹鼓从下方送回，在动作第 1.82 秒就位，然后左手回到前握把。两种换弹的动画时长为 2.40 秒。战术与空仓换弹分别在 1.82 秒和 1.95 秒写入弹药，冷却分别到 2.25 秒和 2.30 秒。空仓换弹会释放枪机。声音沿用游戏内原版素材并重排触发时间。
- [有弹检视](dist/H416-inspect.mp4)对应参考视频约 0.45–17.15 秒。左手先离开前握把，再划过机匣，枪身靠右，平板从左下方抬起。通话前显示标识与头像，结束后黑屏停留，再收起并回正。手臂保留方块外形，没有逐指动作。
- [空仓检视](dist/H416-empty.mp4)取自所给视频约 1.20 到 6.40 秒的动作。确认弹鼓和膛内都没有剩余弹药，按检视键后先横向展示上机匣左侧，拉近后翻到抛壳口一侧，再后拉并释放拉机柄。弹鼓留在枪上，平板收起，枪机保持空仓挂机。两侧的方块手跟着枪身转动。工程里的动作叫 `inspect_empty`，单独的拉机柄分组叫 `charging_handle`。游戏内动作时长 5.20 秒，预览在前后各加了 0.40 秒持枪画面。

四段 MP4 是从模型网格和动画数据生成的无声离线预览。其背景用来观察位移，不包含游戏环境、视线后坐力和其他模组效果。实际客户端中的效果仍需实测。

## 镜头与开镜

参照默认包的 `hk416d_display.json`、`hk416a5_geo.json`、`hk416a5.animation.json`、`ads_presets/renew.json` 和 ACOG TA31 的倍率设置。保留 TaCZ 的持枪、行走、射击和后坐力逻辑，将 `iron_view` 对齐模型自身的目镜。换弹和检视的枪身旋转由 v6 驱动，避免原版旋转叠加。

- 开镜用时 0.24 秒。水平、竖直和纵深方向分别插值，中途侧倾最多 1.6°，到位回正。模型视野从 60° 过渡至 30°。世界视野按 2.5 倍缩放，具体角度受玩家视野设置影响。
- 开镜进度达到 92.5% 时隐藏挡住镜筒的面片，显示红色尖角准星与刻度。使用全画面缩放，镜内外没有两套独立渲染的世界画面。
- [离线开镜预览](dist/H416-ADS.html) 内嵌 31 帧网格渲染和模拟背景，可拖动进度。另有 [换弹](dist/preview/reload.png)、[平板](dist/preview/tablet.png)、[空仓检视](dist/preview/empty.png) 和 [枪机](dist/preview/bolt.png) 画面。预览由打包网格生成，游戏实机效果还需在客户端确认。
- [贴图预览](preview.html) 支持将当前 JAR 拖入页面，单独查看机匣主屏、签名条、状态灯和平板。机匣与平板共用 16×32 图集。检视的 4.16 至 14.16 秒按顺序播放第 88 至 328 帧，帧号从 0 起算。签名条和指示灯各用自己的图集。

## Blockbench 5

1. 在插件列表中安装 [Cameras](https://github.com/JannisX11/blockbench-plugins/blob/master/plugins/cameras.js)，再从本地文件加载 [klukai_live.js](klukai_live.js)。先装插件再开工程，以保留相机类型和 FOV 轨道。
2. 打开 [klukai-hk416-v6.bbmodel](dist/klukai-hk416-v6.bbmodel)。进入透视视图，选择「工具 → 钢铁泪滴 · 切换第一人称」。再点一次返回自由视角。
3. 在动画模式播放 `aim`、`aim_hold`、`aim_out`、`shoot`、`shoot_ads`、`reload`、`reload_empty`、`inspect_special`、`inspect_empty`。用 `camera` 组调整位移和旋转，用 `H416_POV` 编辑 FOV。相机辅助模型默认隐藏。`view` 组提供 `idle_view`、`iron_view` 和 `ocular_center` 参考点。
4. 「工具 → 钢铁泪滴 · 查看识别结果」应显示 4 / 4。动态预览只修改预览缓冲，保存时保持静态 UV。

## 重建与历史

在 Git 历史仓库根目录执行 `py restore.py klukai-hk416-v6`，可从分块存档恢复到 `restored/`，恢复工具会验证每一块和完整工程的 SHA-256。v5、v4、v3、v2 与 1.x 源码保留在 Git 历史中。

在本目录执行 `python -B build.py` 由桌面的 v3 重建。若要使用现有的 v6，将它放在 `dist/klukai-hk416-v6.bbmodel` 并使用 `python -B build.py --reuse-v6`。该选项保留现有工程。游戏里的开镜曲线和定位点仍取自 `rig.py`，修改时请同步。构建可选 `--mc`、`--instance`、`--model`、`--tacz`，输出到 `dist`，不会自动安装。

需要支持 `--release 17` 的 JDK、本机 Minecraft 和 Forge 库、Python 3.11 以上及 NumPy、SciPy、Numba、Pillow。运行 `python -B check_motion.py` 会检查工程、动作轨道、射击位移和声音依赖。安装 FFmpeg 或 imageio-ffmpeg 后，可用 `python -B movies.py` 重新生成四个 MP4。构建器从 Maven Central 读取 JetBrains annotations 并核对 SHA-256。网格包含约 16.8 万个三角形，使用大尺寸图集，性能和光影兼容性需在实际实例中测试。素材归各自作者所有，请保留原作者署名和素材使用限制。
