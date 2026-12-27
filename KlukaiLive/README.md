# 钢铁泪滴 · H416 ｜ Afrel's-live-gunpack 2.12.0

原 Klukai Live 的模组 ID、枪械 ID 和配置路径保持不变。默认在 Oculus 阴影阶段跳过 H416 枪模，持枪、开镜和检视继续使用原有网格。需要恢复枪械投影时，添加 JVM 参数 `-Dklukailive.castShadow=true`。日志里的 `shadow` 统计实际提交次数，`shadow_skipped` 统计跳过次数，均为每帧平均值。

本版适用于 Minecraft 1.20.1、Forge 47.4.29 和 `tacz-forge-1.20.1-1.2.0-hotfix.jar`。TaCZ 枪械 ID 为 `klukailive:h416_steel`。钢铁泪滴有独立的索引、枪械属性、配方、背包图标和显示配置。默认 HK416D 仍然可以单独获取。

[下载 2.12.0 JAR](https://github.com/afrel1024/Afrels-live-gunpack/releases/download/v2.12.0/Afrels-live-gunpack-2.12.0-mc1.20.1-tacz1.2.0-hotfix.jar) · [从源码构建](#重建与历史) · [可选补丁 Afrel's-TaCZ-Optimizer](#可选的客户端优化补丁) · [MIT + NO CLAUDE](LICENSE)

第一人称开火、开镜、收镜和换弹使用七段降噪实录音效。拔匣和插匣声与弹鼓动作同步，空仓换弹保留枪机复位声。第三人称枪声沿用 TaCZ。

## 自定义枪械数值

在游戏实例的 `config/klukailive/h416_steel_data.json` 里修改数值，保存后重启游戏。服务器使用服务端实例中的同名配置，更新后重启服务端。联机建议双方使用一致的配置。外部配置由本模组读取，仅复制 TaCZ 数据包的服务器需要手动更新包内的枪械数据。

- 首次扫描已释放的枪包时自动生成配置。升级 JAR 时保留这份文件。请勿直接修改 `tacz/klukai_h416_steel/data/` 下的生成结果，下次扫描时会重新写入。
- 可以使用完整配置，也可以只保留需要覆盖的字段，例如 `{"ammo_amount":60,"rpm":943}`。缺失字段使用当前 JAR 的默认值，数组需整段填写。调整 `bullet.damage` 时请同时核对 `bullet.extra_damage.damage_adjust` 的分段伤害。
- 2.12.0 默认值为 60 发、943 RPM、基础伤害 23、爆头倍率 2。距离伤害表中，20、199 和 `infinite` 三个节点对应的伤害分别为 23、19.55 和 16.1。散布依次为站立 0.5、移动 0.7、潜行 0.4、趴下 0.3、瞄准 0.1。
- 格式错误、未知字段或曲线时间顺序错误时，本次使用内置默认值并记录错误，保留原配置以便修正。要恢复默认值，先退出游戏，把外部文件改名备份，再启动。
- 从源码构建时，[默认模板](config/h416_steel_data.json) 会打进 JAR。已有的实例配置优先于该模板。可在源码目录运行 `python -B check_balance.py "实例路径"`，在临时目录中检查配置的生成、覆盖和回退。

## 在游戏中使用

1. 退出游戏或停止服务器。保留 TaCZ 和默认枪包。升级时移出旧版 `klukai-live-*.jar`、其他版本的同名模组和 `tacz/Klukai-H416-Steel-*.zip`，避免重复加载同一把枪。自改过的文件请先备份。
2. 将所选版本的 Afrel's-live-gunpack JAR 放入当前实例的 `mods/`。联机时客户端和服务端都安装同一版本。兼容补丁只装在客户端。
3. 启动后 TaCZ 会自动将内置枪包释放到 `tacz/klukai_h416_steel/`。在创造模式搜索「钢铁泪滴」，或在 TaCZ 枪械工作台的步枪分类中找到它。

如果没有生成目录，请检查实例的 `tacz/tacz-pre.toml` 中 `DefaultPackDebug = false`，然后重启。更新前请备份对释放目录的修改。卸载时先处理存档中的枪，再移出 JAR 和释放目录。

- 工作台配方沿用 HK416D，消耗 64 个铁锭、16 个金锭和 8 个石英。弹药是 `tacz:556x45`。弹鼓默认容量为 60 发。
- 镜具和其他外观配件固定。装弹时检视可看到平板通话，完全空仓时检视可看到枪机动作。射击、换弹和两个检视动作均保留简化手臂。
- 查错时在 `logs/latest.log` 搜索 `Afrel's-live-gunpack registered` 和 `Loaded klukailive:h416_steel v7`。前者表示模型类型已注册，后者表示已读取网格。如果列表里没有新枪，请先核对释放目录中是否存在 `gunpack.meta.json`，以及枪包是否已启用。如果看到 `Model unavailable`，请核对 JAR 和 TaCZ 版本。

## 可选的客户端优化补丁

[Afrel's-TaCZ-Optimizer](https://github.com/afrel1024/Afrels-TaCZ-Optimizer) 用于解决 TaCZ Accel 与 Accelerated Rendering 在开启光影时的顶点格式兼容问题。枪包可以独立使用，H416 的轻量网格、阴影优化和 F9 动态贴图开关均已内置。

- **适配版本**为 TaCZ Accel 1.3.6（依赖 Quantified API 2.1.0 或以上）、Accelerated Rendering 1.0.17 和 Oculus 1.8.0。默认适配的光影包是 `ComplementaryReimagined_r5.9.3.zip`。
- **安装时**，退出游戏，将 [优化补丁 1.1.1 的 JAR](https://github.com/afrel1024/Afrels-TaCZ-Optimizer/releases/download/v1.1.1/Afrels-TaCZ-Optimizer-1.1.1.jar) 放入客户端的 `mods/` 目录。服务器无需安装。
- **从旧版升级时**，先移出 `h416-accel-compat-*.jar`。两个版本共用模组 ID，不能同时安装。

[查看其他光影包的设置方法与排查说明](https://github.com/afrel1024/Afrels-TaCZ-Optimizer#兼容范围与排查)

## 动态贴图开关

- 进入游戏后按 **F9** 切换，快捷栏上方会提示开关状态。默认开启，可在「选项 → 控制 → 按键绑定」中搜索「切换动态贴图」改键。
- 也可在 Forge 的「模组 → Afrel's-live-gunpack → 配置」中切换。选项只影响本机，自动保存到当前实例的 `config/klukailive-client.toml`，无需重启。
- 关闭后，机匣角色屏、签名条、指示灯和平板分别使用独立静态小图。开镜、射击、换弹和检视动作保持原样。切换时会释放闲置的屏幕贴图，重新开启时首次显示可能短暂停顿。
- 对比性能时，在相同视角下分别保持两种状态各 8 秒。查看 `logs/latest.log` 中的 `Afrel's-live-gunpack perf`，`dynamicTextures=true` 为动态，`false` 为静态。

## 光影与 GPU 加速

- **模型清理**按对象分别检查遮挡，仅删除隐藏候选面及失去引用的顶点。原网格清理 2,597 张三角面，光影轻量网格单独清理 878 张。后照门、镜座、透明镜片、手臂、准心和动态显示面均保留。保留面的坐标和 UV 沿用上一版。极窄缝隙和未采样的视角仍可能存在差异。
- **开光影时**，默认使用 54,396 个三角形的轻量网格。关闭光影时使用 165,396 个三角形。准心、目镜、镜片、手臂和动态显示面均保留原网格。需要对比原模型时，可添加 JVM 参数 `-Dklukailive.fullMesh=true` 后重启。
- **动态贴图**保留原始分辨率和帧序。机匣角色屏与检视平板分开载入。原图集的 RGBA8 基础层为 256 MiB，拆分后机匣为 24 MiB，平板为 136 MiB。首次显示平板时可能出现加载停顿，之后贴图可继续驻留显存。
- **对比帧率**时，保持第一人称视角、地点和光影设置不变，分别主手空手、持枪、开镜各停留 8 秒。在 `logs/latest.log` 搜索 `Afrel's-live-gunpack perf`。切换状态后跳过第 1 秒，每 4 秒汇总一次。主手空手为 `empty_main`，手持本枪为 `held`，开镜为 `ads`。菜单和暂停时不计入。
- `frame_ms` 是平均每帧耗时，`submit_ms` 是本模组在渲染线程提交绘制的平均每帧耗时，不能用它直接推算 GPU 耗时。`free_vram_mib` 取自显卡驱动，不支持查询时显示 -1。
- **确认加速**时搜索 `Afrel's-live-gunpack shader meshes`。启用 Oculus 1.8.0 和 Accelerated Rendering 1.0.17 的手部加速与 Iris 兼容后，可复用固定网格缓存。动态显示面单独绘制。无光影时沿用第一人称 GPU 缓存。没有 Accelerated Rendering 时仍能使用光影轻量网格。

## 按参考视频调整的动作

- **开火**在腰射时保留 0.48° 的短促上扬和轻微后移。开镜到位时改为绕绿色十字交点旋转 0.068°，取消原先叠加的根骨、相机和约束动画。瞄准进度从 92.5% 到 99% 之间逐步校正镜筒与十字的中心，连射只取最近一次脉冲。枪机仍会往复。保留 TaCZ 原有的视线后坐力、散布和弹道，准星在屏幕中的跳动与游戏视线转动分别计算。
- **换弹**对应参考视频约 2.90–5.30 秒。左手取下弹鼓，枪身向右抬高，弹鼓从下方送回，在动作第 1.82 秒就位，然后左手回到前握把。两种换弹的动画时长为 2.40 秒。战术与空仓换弹分别在 1.82 秒和 1.95 秒写入弹药，冷却分别到 2.25 秒和 2.30 秒。空仓换弹会释放枪机。第一人称使用降噪实录音效，空仓换弹额外保留枪机复位声。
- **有弹检视**对应参考视频约 0.45–17.15 秒。左手先离开前握把，再划过机匣，枪身靠右，平板从左下方抬起。通话前显示标识与头像，结束后黑屏停留，再收起并回正。手臂保留方块外形，没有逐指动作。
- **空仓检视**取自所给视频约 1.20 到 6.40 秒的动作。确认弹鼓和膛内都没有剩余弹药，按检视键后先横向展示上机匣左侧，拉近后翻到抛壳口一侧，再后拉并释放拉机柄。弹鼓留在枪上，平板收起，枪机保持空仓挂机。两侧的方块手跟着枪身转动。工程里的动作叫 `inspect_empty`，单独的拉机柄分组叫 `charging_handle`。游戏内动作时长 5.20 秒，预览在前后各加了 0.40 秒持枪画面。

运行 `python -B movies.py` 可在 `dist/` 下生成四段无声 MP4 预览。其背景用来观察位移，不包含游戏环境、视线后坐力和其他模组效果。实际客户端中的效果仍需实测。

## 镜头与开镜

参照默认包的 `hk416d_display.json`、`hk416a5_geo.json`、`hk416a5.animation.json`、`ads_presets/renew.json` 和 ACOG TA31 的倍率设置。保留 TaCZ 的持枪、行走、射击和后坐力逻辑，将 `iron_view` 对齐模型自身的目镜。换弹和检视的枪身旋转由 v7 驱动，避免原版旋转叠加。

- 开镜用时 0.24 秒。水平、竖直和纵深方向分别插值，中途侧倾最多 1.6°，到位回正。模型视野从 60° 过渡至 30°。世界视野按 2.5 倍缩放，具体角度受玩家视野设置影响。
- 开镜进度达到 92.5% 时隐藏挡住镜筒的面片，显示绿色十字准心。左右粗横线外端的间距占镜内直径约 71%，中央细线连接上下镜缘，十字下方有分划及数字 4、6。刻度按截图绘制，未按游戏弹道标定。使用全画面缩放，镜内外没有两套独立渲染的世界画面。
- 构建后可在浏览器打开 `dist/H416-ADS.html`，拖动进度查看 31 帧开镜过程。静态预览位于 `dist/preview/`。
- [贴图预览](preview.html) 支持将当前 JAR 拖入页面，单独查看机匣主屏、签名条、状态灯和平板。Blockbench 中机匣与平板共用 16×32 图集，JAR 中分别存放为 3 行和 17 行。检视的 4.16 至 14.16 秒按顺序播放第 88 至 328 帧，帧号从 0 起算。签名条和指示灯各用自己的图集。

## Blockbench 5

1. 在插件列表中安装 [Cameras](https://github.com/JannisX11/blockbench-plugins/blob/master/plugins/cameras.js)，再从本地文件加载 [klukai_live.js](klukai_live.js)。先装插件再开工程，以保留相机类型和 FOV 轨道。
2. 打开恢复出的 `klukai-hk416-v8.bbmodel`。进入透视视图，选择「工具 → 钢铁泪滴 · 切换第一人称」。再点一次返回自由视角。
3. 在动画模式播放 `aim`、`aim_hold`、`aim_out`、`shoot`、`shoot_ads`、`reload`、`reload_empty`、`inspect_special`、`inspect_empty`。用 `camera` 组调整位移和旋转，用 `H416_POV` 编辑 FOV。相机辅助模型默认隐藏。`view` 组提供 `idle_view`、`iron_view` 和 `ocular_center` 参考点。
4. 「工具 → 钢铁泪滴 · 查看识别结果」应显示 4 / 4。动态预览只修改预览缓冲，保存时保持静态 UV。

## 重建与历史

在 Git 历史仓库根目录执行 `py restore.py klukai-hk416-v8`，可恢复当前工程。v8 在同一元素内移除了 2,597 张面及 2,709 个不再被引用的顶点。原始 v7 仍是生成两套网格的输入文件。

`visibility.json` 分别保存原网格和光影网格的删除清单，构建前会验证几何指纹。清单从 2.7.0 的两份原始网格生成，常规构建无需重新计算。需要复查时，在本目录运行 `python -B prune.py <2.7.0的JAR路径>`，需要支持 OpenMP 的 G++ 及下文列出的 Python 依赖。检测按刚性元素分别从顶点、边和面内向多个方向发射射线，复查时不使用其他待删除的面作为遮挡物，再根据动作预览保留画面中出现的候选面和相邻面。不会合并 UV 接缝或改动骨骼和关键帧。

在 Git 历史仓库根目录执行 `py restore.py klukai-hk416-v7`，可从分块存档恢复到 `restored/`，恢复工具会验证每一块和完整工程的 SHA-256。v6、v5、v4、v3、v2 与 1.x 源码保留在 Git 历史中。

以下示例从仓库根目录运行。需要先安装 Minecraft 1.20.1、Forge 47.4.29 和指定版本的 TaCZ，并将路径与实例名改为本机的值。如果已经恢复过 v7，跳过第一行。复制前请确认 `dist/` 中没有需要保留的同名编辑稿。

```powershell
py restore.py klukai-hk416-v7
py -m pip install numpy scipy numba pillow
New-Item -ItemType Directory -Path .\KlukaiLive\dist -Force
Copy-Item -LiteralPath .\restored\klukai-hk416-v7.bbmodel -Destination .\KlukaiLive\dist\ -Confirm
py -B .\KlukaiLive\build.py --reuse-v7 --mc "D:\Minecraft\.minecraft" --instance "我的实例"
```

编译光影加速接口时，构建器会在 TaCZ 所在目录查找 `acceleratedrendering-1.0.17-1.20.1-alpha.jar`。也可以用 `--ar` 指定该文件的完整路径。该依赖不会打包进成品。

构建器会在 `KlukaiLive/dist/` 中输出带内置枪包的 JAR。`--mc` 指向含 `libraries/` 和 `versions/` 的目录。默认从 `versions/<实例名>/mods/` 读取 TaCZ，也可用 `--tacz` 指定它的完整路径。

维护旧工程时，可在本目录执行 `python -B build.py` 由桌面的 v3 重建。若要使用现有的 v7，将它放在 `dist/klukai-hk416-v7.bbmodel` 并使用 `python -B build.py --reuse-v7`。此选项保留输入 v7，并重新生成 v8，编辑过的 v8 请先另存。游戏里的开镜曲线和定位点仍取自 `rig.py`，修改时请同步。构建可选 `--mc`、`--instance`、`--model`、`--tacz`，输出到 `dist`，不会自动安装。

需要支持 `--release 17` 的 JDK、本机 Minecraft 和 Forge 库、Python 3.11 以上及 NumPy、SciPy、Numba、Pillow。`check_motion.py` 可通过环境变量 `TACZ_INSTANCE` 指定实例目录，默认读取桌面「我的世界」目录下的「鱼潮暗涌-new」实例。设置好实例路径后，运行 `python -B check_motion.py` 可检查工程、动作轨道、射击位移和声音依赖。安装 FFmpeg 或 imageio-ffmpeg 后，可用 `python -B movies.py` 重新生成四个 MP4。构建器从 Maven Central 读取 JetBrains annotations 并核对 SHA-256。生成光影网格还需要 Node.js 18 或更新版本。构建器在临时目录中读取 npm 的 meshoptimizer 0.25.0，校验 SHA-512 后使用其中的简化器，成品运行不依赖 Node.js。

## 许可范围

原创代码与文档采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)。第三方模型、纹理、角色美术、原始动画和游戏资源的权利归各自权利人所有，使用时请遵守各自的授权条件。
