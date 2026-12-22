# 钢铁泪滴 · H416

**Klukai Live 2.3.0** 为 TaCZ 添加一把独立的可露凯主题 H416。机匣上的角色屏、签名条和状态灯会随动作变化。装弹时按检视键可以接起平板通话，打空弹鼓和枪膛后再按检视键，会翻转枪身检查抛壳口并拉动拉机柄。

[下载客户端 JAR](https://github.com/afrel1024/klukai-hk416-history/releases/download/v2.3.0/klukai-live-2.3.0-mc1.20.1-tacz1.2.0-hotfix.jar) · [下载配套枪包 ZIP](https://github.com/afrel1024/klukai-hk416-history/releases/download/v2.3.0/Klukai-H416-Steel-2.3.0.zip) · [版本说明](https://github.com/afrel1024/klukai-hk416-history/releases/tag/v2.3.0) · [构建与动画指南](KlukaiLive/README.md) · [MIT + NO CLAUDE](LICENSE)

| 空仓检视 | 有弹检视 |
| --- | --- |
| ![侧转枪身展示机匣屏幕](preview/v7-empty.png) | ![左手举起平板进行通话](preview/v7-tablet.png) |

以上为 v7 模型离线渲染。[查看镜内准心](preview/v7-aim.png) · [查看换弹动作](preview/v7-reload.png)

## 在游戏里使用

适配 **Minecraft 1.20.1、Forge 47.4.29、TaCZ 1.2.0-hotfix**。枪械 ID 为 `klukailive:h416_steel`，可与默认 HK416D 同时使用。固定瞄具提供 2.5 倍缩放，镜内有绿色十字和黑色分划。

**完整安装需要两个文件。** 请从 [v2.3.0 Release](https://github.com/afrel1024/klukai-hk416-history/releases/tag/v2.3.0) 下载客户端 JAR 和配套枪包 ZIP。GitHub 自动生成的 Source code 压缩包是仓库源码，无法直接作为枪包加载。

| 文件 | 放入游戏实例中的目录 |
| --- | --- |
| `klukai-live-2.3.0-mc1.20.1-tacz1.2.0-hotfix.jar` | 客户端的 `mods/` |
| `Klukai-H416-Steel-2.3.0.zip` | `tacz/`，保持压缩。联机时服务端和客户端都需要安装 |

退出游戏后再安装，每个目录只保留对应文件的一个版本。启动后在创造模式搜索「钢铁泪滴」，也可以在 TaCZ 枪械工作台的步枪分类中找到它。弹药类型为 `tacz:556x45`。

## 恢复 Blockbench 工程

[下载 main 分支](https://github.com/afrel1024/klukai-hk416-history/archive/refs/heads/main.zip)并解压，或克隆仓库。打开仓库根目录，在终端运行以下命令。恢复工程只需 Python 3 标准库。

```powershell
py restore.py klukai-hk416-v7
```

输出文件为 `restored/klukai-hk416-v7.bbmodel`。使用 Blockbench 5 时，请先安装 Cameras 并加载 [klukai_live.js](KlukaiLive/klukai_live.js)，再打开工程。按[第一人称预览说明](KlukaiLive/README.md#blockbench-5)查看开镜、开火、换弹和两种检视。

<details>
<summary>历史版本与文件校验</summary>

| 用途 | 命令 |
| --- | --- |
| 列出版本 | `py restore.py --list` |
| 恢复 v6 | `py restore.py klukai-hk416-v6` |
| 恢复早期拆件版 | `py restore.py klukai-hk416-organized-animated-parts-v2` |
| 恢复全部工程 | `py restore.py --all` |

不带参数运行脚本会恢复 v3。脚本根据 [versions](versions/) 中的清单拼接 `objects/` 下的分块，核对每块及完整工程的 SHA-256 和总长度。遇到同名文件时会停止，请先保存编辑稿。

早期贴图实验位于 `legacy-textures/`。如要从拆件版重建 v3，[build_v3.py](tools/build_v3.py) 还需要原始 GLB 文件。直接恢复已存档的版本无需这些文件。

</details>

## 许可与素材

本项目的原创代码和文档采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)，使用 [the-shop/mitnc](https://github.com/the-shop/mitnc/tree/c60939f0d38bcd3368c16680de33d2cf96adb87a) 发布的文本。第 2 节列出了对 Anthropic 及相关主体的限制。

这是非官方玩家项目。第三方模型、纹理、角色美术、原始动画及游戏资源归各自权利人所有，使用和分发这些素材须遵守各自的授权条件。仓库许可证不授予这些素材的再许可权。
