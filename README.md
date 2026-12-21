# Klukai H416 · Blockbench

每个版本的清单在 versions 中。objects 是去重后的原始文件分片。下载整个仓库后在根目录运行以下命令，使用 Python 3 即可。

    py restore.py --list
    py restore.py klukai-hk416-organized-animated-parts-v2

省略名称时还原最新版。可以使用 --all 恢复所有版本。输出到 restored 目录，已有文件不会被覆盖。每次还原都会检查长度及 SHA-256。

初始整枪与弹匣为输入文件。v2 为重新制作的基线，随后三种贴图实验及 static-screens 仅供追溯，含错误映射。
