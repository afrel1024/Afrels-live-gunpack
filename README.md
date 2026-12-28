# Afrel's-live-gunpack ｜ 钢铁泪滴 · H416

**Afrel's-live-gunpack 2.12.1** 为 TaCZ 添加一把独立的可露凯主题 H416。机匣上的角色屏、签名条和状态灯会随动作变化。装弹时按检视键可以接起平板通话，打空弹鼓和枪膛后再按检视键，会翻转枪身检查抛壳口并拉动拉机柄。

[下载内置枪包的 JAR](https://github.com/afrel1024/Afrels-live-gunpack/releases/download/v2.12.1/Afrels-live-gunpack-2.12.1-mc1.20.1-tacz1.2.0-hotfix.jar) · [版本说明](https://github.com/afrel1024/Afrels-live-gunpack/releases/tag/v2.12.1) · [构建与动画指南](KlukaiLive/README.md) · [可选补丁 Afrel's-TaCZ-Optimizer](#可选的客户端优化补丁) · [MIT + NO CLAUDE](LICENSE)

2.12.1 修正了 X300 战术灯偏转 90° 的问题。灯座现已贴合护木侧导轨，KLUKAI 标志与按钮朝外。[查看修复前后对比](preview/X300-fit.png)

| 空仓检视 | 有弹检视 |
| --- | --- |
| ![侧转枪身展示机匣屏幕](preview/v7-empty.png) | ![左手举起平板进行通话](preview/v7-tablet.png) |

以上为 v7 模型离线渲染。[查看镜内准心](preview/v7-aim.png) · [查看换弹动作](preview/v7-reload.png)

原 Klukai Live 更名为 **Afrel's-live-gunpack**。保留模组 ID `klukailive`、枪械 ID `klukailive:h416_steel` 和原配置。升级时只保留一个版本的 JAR。枪包内置 H416 的光影优化，默认跳过 Oculus 阴影阶段的枪模绘制，添加 JVM 参数 `-Dklukailive.castShadow=true` 可恢复枪械投影。

第一人称开火、开镜、收镜和换弹使用七段降噪实录音效。拔匣和插匣声与弹鼓动作同步，空仓换弹保留枪机复位声。第三人称枪声沿用 TaCZ。

## 自定义枪械数值

首次启动后，编辑实例里的 `config/klukailive/h416_steel_data.json`，保存并重启即可生效。联机时请同步更新服务器配置。已有外部配置会保留，优先于 JAR 内置的默认值。

默认弹量为 60 发，射速 943 RPM，基础伤害 23，爆头倍率 2。调整远距离伤害时，请同时检查 `bullet.extra_damage.damage_adjust`。[默认数值文件](KlukaiLive/config/h416_steel_data.json) · [配置与重置方法](KlukaiLive/README.md#自定义枪械数值)

如果旧版直接修改过已释放的 `tacz/klukai_h416_steel/data/klukailive/data/guns/h416_steel_data.json`，请在升级前备份到枪包目录之外，再将改动迁移到外部配置。

## 动态贴图开关

- 进入游戏后按 **F9** 切换，快捷栏上方会提示开关状态。默认开启，可在「选项 → 控制 → 按键绑定」中搜索「切换动态贴图」改键。
- 也可在 Forge 的「模组 → Afrel's-live-gunpack → 配置」中切换。选项只影响本机，自动保存到当前实例的 `config/klukailive-client.toml`，无需重启。
- 关闭后，机匣角色屏、签名条、指示灯和平板分别使用独立静态小图。开镜、射击、换弹和检视动作保持原样。切换时会释放闲置的屏幕贴图，重新开启时首次显示可能短暂停顿。
- 对比性能时，在相同视角下分别保持两种状态各 8 秒。查看 `logs/latest.log` 中的 `Afrel's-live-gunpack perf`，`dynamicTextures=true` 为动态，`false` 为静态。

## 光影与 GPU 加速

- **模型清理**按对象分别检查遮挡，仅删除隐藏候选面及失去引用的顶点。原网格清理 2,601 张三角面，光影轻量网格单独清理 879 张。后照门、镜座、透明镜片、手臂、准心和动态显示面均保留。极窄缝隙和未采样的视角仍可能存在差异。
- **开光影时**，默认使用 54,526 个三角形的轻量网格。关闭光影时使用 166,126 个三角形。准心、目镜、镜片、手臂和动态显示面均保留原网格。需要对比原模型时，可添加 JVM 参数 `-Dklukailive.fullMesh=true` 后重启。
- **动态贴图**保留原始分辨率和帧序。机匣角色屏与检视平板分开载入。原图集的 RGBA8 基础层为 256 MiB，拆分后机匣为 24 MiB，平板为 136 MiB。首次显示平板时可能出现加载停顿，之后贴图可继续驻留显存。
- **对比帧率**时，保持第一人称视角、地点和光影设置不变，分别主手空手、持枪、开镜各停留 8 秒。在 `logs/latest.log` 搜索 `Afrel's-live-gunpack perf`。切换状态后跳过第 1 秒，每 4 秒汇总一次。主手空手为 `empty_main`，手持本枪为 `held`，开镜为 `ads`。菜单和暂停时不计入。
- `frame_ms` 是平均每帧耗时，`submit_ms` 是本模组在渲染线程提交绘制的平均每帧耗时，不能用它直接推算 GPU 耗时。`free_vram_mib` 取自显卡驱动，不支持查询时显示 -1。
- **确认加速**时搜索 `Afrel's-live-gunpack shader meshes`。启用 Oculus 1.8.0 和 Accelerated Rendering 1.0.17 的手部加速与 Iris 兼容后，可复用固定网格缓存。动态显示面单独绘制。无光影时沿用第一人称 GPU 缓存。没有 Accelerated Rendering 时仍能使用光影轻量网格。

## 在游戏里使用

适配 **Minecraft 1.20.1、Forge 47.4.29、TaCZ 1.2.0-hotfix**。枪械 ID 为 `klukailive:h416_steel`，可与默认 HK416D 同时使用。固定瞄具提供 2.5 倍缩放，镜内有绿色十字和黑色分划。

1. 退出游戏或停止服务器。保留 TaCZ 和默认枪包。升级时移出旧版 `klukai-live-*.jar`、其他版本的同名模组和 `tacz/Klukai-H416-Steel-*.zip`，避免重复加载同一把枪。自改过的文件请先备份。
2. 将 [Afrel's-live-gunpack 2.12.1 JAR](https://github.com/afrel1024/Afrels-live-gunpack/releases/download/v2.12.1/Afrels-live-gunpack-2.12.1-mc1.20.1-tacz1.2.0-hotfix.jar) 放入当前实例的 `mods/`。联机时客户端和服务端都安装这一份 JAR。
3. 启动后 TaCZ 会自动将内置枪包释放到 `tacz/klukai_h416_steel/`。在创造模式搜索「钢铁泪滴」，或在 TaCZ 枪械工作台的步枪分类中找到它。

如果没有生成目录，请检查实例的 `tacz/tacz-pre.toml` 中 `DefaultPackDebug = false`，然后重启。更新前请备份对释放目录的修改。卸载时先处理存档中的枪，再移出 JAR 和释放目录。

弹药类型为 `tacz:556x45`。GitHub 的 Source code 压缩包用于查看源码。

## 可选的客户端优化补丁

[Afrel's-TaCZ-Optimizer](https://github.com/afrel1024/Afrels-TaCZ-Optimizer) 用于解决 TaCZ Accel 与 Accelerated Rendering 在开启光影时的顶点格式兼容问题。枪包可以独立使用，H416 的轻量网格、阴影优化和 F9 动态贴图开关均已内置。

- **适配版本**为 TaCZ Accel 1.3.6（依赖 Quantified API 2.1.0 或以上）、Accelerated Rendering 1.0.17 和 Oculus 1.8.0。默认适配的光影包是 `ComplementaryReimagined_r5.9.3.zip`。
- **安装时**，退出游戏，将 [优化补丁 1.1.1 的 JAR](https://github.com/afrel1024/Afrels-TaCZ-Optimizer/releases/download/v1.1.1/Afrels-TaCZ-Optimizer-1.1.1.jar) 放入客户端的 `mods/` 目录。服务器无需安装。
- **从旧版升级时**，先移出 `h416-accel-compat-*.jar`。两个版本共用模组 ID，不能同时安装。

[查看其他光影包的设置方法与排查说明](https://github.com/afrel1024/Afrels-TaCZ-Optimizer#兼容范围与排查)

## 恢复 Blockbench 工程

[下载 main 分支](https://github.com/afrel1024/Afrels-live-gunpack/archive/refs/heads/main.zip)并解压，或克隆仓库。打开仓库根目录，在终端运行以下命令。恢复工程只需 Python 3 标准库。

```powershell
py restore.py klukai-hk416-v8
```

输出文件为 `restored/klukai-hk416-v8.bbmodel`。使用 Blockbench 5 时，请先安装 Cameras 并加载 [klukai_live.js](KlukaiLive/klukai_live.js)，再打开工程。按[第一人称预览说明](KlukaiLive/README.md#blockbench-5)查看开镜、开火、换弹和两种检视。

<details>
<summary>历史版本与文件校验</summary>

| 用途 | 命令 |
| --- | --- |
| 列出版本 | `py restore.py --list` |
| 恢复清理前的 v7 | `py restore.py klukai-hk416-v7` |
| 恢复 v6 | `py restore.py klukai-hk416-v6` |
| 恢复早期拆件版 | `py restore.py klukai-hk416-organized-animated-parts-v2` |
| 恢复全部工程 | `py restore.py --all` |

不带参数运行脚本会恢复 v3。脚本根据 [versions](versions/) 中的清单拼接 `objects/` 下的分块，核对每块及完整工程的 SHA-256 和总长度。遇到同名文件时会停止，请先保存编辑稿。

早期贴图实验位于 `legacy-textures/`。如要从拆件版重建 v3，[build_v3.py](tools/build_v3.py) 还需要原始 GLB 文件。直接恢复已存档的版本无需这些文件。

</details>

## 许可与素材

本项目的原创代码和文档采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)，使用 [the-shop/mitnc](https://github.com/the-shop/mitnc/tree/c60939f0d38bcd3368c16680de33d2cf96adb87a) 发布的文本。第 2 节列出了对 Anthropic 及相关主体的限制。

这是非官方玩家项目。第三方模型、纹理、角色美术、原始动画及游戏资源归各自权利人所有，使用和分发这些素材须遵守各自的授权条件。仓库许可证不授予这些素材的再许可权。
