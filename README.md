# 钢铁泪滴 · H416

**Klukai Live 2.6.0** 为 TaCZ 添加一把独立的可露凯主题 H416。机匣上的角色屏、签名条和状态灯会随动作变化。装弹时按检视键可以接起平板通话，打空弹鼓和枪膛后再按检视键，会翻转枪身检查抛壳口并拉动拉机柄。

[下载内置枪包的 JAR](https://github.com/afrel1024/klukai-hk416-history/releases/download/v2.6.0/klukai-live-2.6.0-mc1.20.1-tacz1.2.0-hotfix.jar) · [版本说明](https://github.com/afrel1024/klukai-hk416-history/releases/tag/v2.6.0) · [构建与动画指南](KlukaiLive/README.md) · [MIT + NO CLAUDE](LICENSE)

| 空仓检视 | 有弹检视 |
| --- | --- |
| ![侧转枪身展示机匣屏幕](preview/v7-empty.png) | ![左手举起平板进行通话](preview/v7-tablet.png) |

以上为 v7 模型离线渲染。[查看镜内准心](preview/v7-aim.png) · [查看换弹动作](preview/v7-reload.png)

## 光影与 GPU 加速

- **开启 Oculus 光影包**时，2.6.0 通过 Accelerated Rendering 缓存固定网格，逐帧更新动态贴图。弹匣、枪机和手臂仍独立运动。适配目标为 Oculus 1.8.0 和 Accelerated Rendering 1.0.17（Forge 1.20.1），需启用手部加速和 Iris 兼容。
- **确认加速**时，在第一人称持枪后打开 `logs/latest.log`，搜索 `Klukai Live shader meshes`。分子和分母相等表示当前可见的固定网格全部加速。分子为 0 表示仍在走兼容路径。动态屏幕单独绘制，不计入这个数字。
- **关闭光影包**时沿用 2.5.0 的第一人称 GPU 缓存，日志标记为 `Klukai Live GPU ready`。遇到画面问题可临时添加 JVM 参数 `-Dklukailive.cpu=true`，重启后对比。
- **兼容性**　未安装 Accelerated Rendering 或渲染接口不可用时，仍可通过原绘制路径使用光影。

## 在游戏里使用

适配 **Minecraft 1.20.1、Forge 47.4.29、TaCZ 1.2.0-hotfix**。枪械 ID 为 `klukailive:h416_steel`，可与默认 HK416D 同时使用。固定瞄具提供 2.5 倍缩放，镜内有绿色十字和黑色分划。

1. 退出游戏或停止服务器。保留 TaCZ 和默认枪包。升级时移出旧版 Klukai Live JAR 和 `tacz/Klukai-H416-Steel-*.zip`，避免重复加载同一把枪。自改过的文件请先备份。
2. 将 [Klukai Live 2.6.0 JAR](https://github.com/afrel1024/klukai-hk416-history/releases/download/v2.6.0/klukai-live-2.6.0-mc1.20.1-tacz1.2.0-hotfix.jar) 放入当前实例的 `mods/`。联机时客户端和服务端都安装这一份 JAR。
3. 启动后 TaCZ 会自动将内置枪包释放到 `tacz/klukai_h416_steel/`。在创造模式搜索「钢铁泪滴」，或在 TaCZ 枪械工作台的步枪分类中找到它。

如果没有生成目录，请检查实例的 `tacz/tacz-pre.toml` 中 `DefaultPackDebug = false`，然后重启。更新前请备份对释放目录的修改。卸载时先处理存档中的枪，再移出 JAR 和释放目录。

弹药类型为 `tacz:556x45`。GitHub 的 Source code 压缩包用于查看源码。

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
