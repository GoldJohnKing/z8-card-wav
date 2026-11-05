# 来源、署名与许可范围

本项目从本地 NikonFirmwarePatch-v0.3.0-r1 工作区的 04.23 卡内 WAV 实现中单独提取。独立打包日期：2026-11-05。

- Z9 上游：[s3lemming/z9-firmware-patch](https://github.com/s3lemming/z9-firmware-patch)，固定 commit 88a6f3e5195d7f38792dc8eddeb1526fde4096dc，GPL-3.0-or-later。其原始署名和许可保留在 z8cardwav/NOTICE、z8cardwav/LICENSE，逐文件来源保留在 z8cardwav/source-provenance.json。
- Z8 移植、04.23 暂存确认及卡 IO 实现来自 NikonFirmwarePatch 的本地工程；对应公开工程为 [PIPA12344/NikonFirmwarePatch-04.18](https://github.com/PIPA12344/NikonFirmwarePatch-04.18)，上游主项目为 [XinmiaoZhao/NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)。本次提取的原始文件哈希见 docs/extraction-provenance.json。
- z8cardwav/envelope.py 来自本地 z8prores/package.py，GPL-3.0-only；包含容器校验和 XOR 参数恢复，不引入 ProRes 功能修改。容器格式研究参考 Nikon Hacker 的 Package.cs；不包含该 C# 文件或其查找表。
- z8cardwav/cli.py、__main__.py、独立说明、测试和发布工具为本次拆分新增；GPL-3.0-only。stack.py 仅调整包导入和 LLVM 路径，原作者署名与移植来源保留。

Copyright (C) 2026 NikonFirmwarePatch contributors.

整体采用 GPL-3.0-only，与继承文件中的 GPL-3.0-or-later 授权兼容；原文件授权声明继续有效。软件许可不改变用户提供的 Nikon 固件或音频的权利。上游作者没有因本次提取而审阅、认可或保证此独立工具。

Python、LLVM 和可选的 Unicorn 测试运行库由用户另外安装，保留各自许可；不随源码包分发。项目不含原厂或修改后的完整固件、解包模块、重放原厂指令的机器码、卡镜像、音频素材、编译器、凭据或私人研究数据。构建所需的原厂指令和资源从用户提供的精确输入现场读取。

软件按 LICENSE 中的无担保条款提供。实验固件可能造成数据丢失、卡损坏或相机故障；本次独立构建的离线通过不构成相机安全或安装成功保证。
