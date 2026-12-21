# 钢铁泪滴 H416 · Blockbench

**当前工程为 klukai-hk416-v3.bbmodel**，由 organized-animated-parts-v2 重建。

![机匣和独立平板的网格渲染](preview/screens.png)

## 取回工程

下载并解压仓库，或用 Git 克隆，在仓库根目录运行以下命令。恢复只需要 Python 3 标准库。

| 操作 | 命令 |
| --- | --- |
| 取回 v3 | `py restore.py` |
| 查看版本列表 | `py restore.py --list` |
| 取回 v2 | `py restore.py klukai-hk416-organized-animated-parts-v2` |
| 取回所有版本 | `py restore.py --all` |

输出在 restored 目录。已有同名文件时会停止。每个版本的清单在 versions 中，objects 中是去重的原始数据片段。恢复时会检查每个片段、整个文件的 SHA-256 和总长度。请从 main 最新版本运行脚本。

## v3 的改动

- 平板的 40 个面使用同一个通话画面。机匣上的 85 个主屏面和 28 个签名条面在两套枪身上分别映射。顶端小图标也固定在单帧。UV 指向内嵌原图的帧，纹理面板会看到完整图集。
- 默认显示 HD，重叠的 legacy 网格隐藏且关闭导出。
- 两种检视动作的左右手由原始 GLB 腕部、掌指及肘部轨迹简化。特殊检视左手靠近平板边缘。换弹左手跟随弹匣，右手保持握把。两个 arm_preview 网格仅用于预览，关闭了导出。手部定位组为 lefthand_pos 和 righthand_pos。
- 这是通用 Blockbench 工程。渲染图为局部网格视图，未运行 TaCZ 客户端。

![左至右为空仓检视、换弹、特殊检视](preview/arms.png)

## 源文件与历史

最早两份是原始整枪与弹匣输入。v2 之后、v3 之前的修图实验存在错误映射，仅作历史记录。legacy-textures 保存早期实验贴图，v3 不引用它们。

tools/build_v3.py 的参数是包含已还原 v2 和 weapon_rif_m4a1_silencer 目录的路径。后者需要本地原始 inspect_special.glb、inspect_empty.glb、weapon_rif_m4a1_silencer.glb。重新构建需要 NumPy 和 SciPy，运行会更新同目录下的 v3。tools/render.py 需要同一路径及 Pillow、Numba。仅取回工程时无须这些工具和 GLB。
