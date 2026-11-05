# Z8 Card WAV Shutter Sound

Nikon Z8 C3.11 **卡内自定义 WAV 快门声独立源码工具**。从官方 C3.11 构建仅启用卡内 WAV 的固件，不包含 ProRes、预拍、像素位移、开放门、Log 或 View Assist 修改。

提取自 NikonFirmwarePatch 的 04.23 卡内 WAV 实现。保留原厂 A–E 声音，新增存储卡文件选择、CUS 显示、选择持久化、双次读取确认、暂存和对齐 IO。上游为 [s3lemming/z9-firmware-patch](https://github.com/s3lemming/z9-firmware-patch/tree/88a6f3e5195d7f38792dc8eddeb1526fde4096dc)，来源及许可见 [NOTICE.md](NOTICE.md)。

这是实验固件；离线检查不代表实机安全。可能造成数据丢失或相机故障。本独立配方尚未进行完整 QEMU 或实机验证。参见 [验证范围](docs/VALIDATION.md)。

## 构建

需要 Python 3.10+ 和带 AArch64 后端的 LLVM。LLVM 目录必须同时包含 clang、ld.lld、llvm-nm、llvm-objcopy、llvm-objdump。此次本地核验编译器见验证记录。构建只依赖 Python 标准库，不需要安装 NumPy 或其他固件功能的依赖。

自行取得官方 Nikon Z8 C3.11 更新包。支持的输入为 99,051,117 字节，SHA256：

~~~text
d67413c2ede6b9ce8887175f20700bd9fbad2a973a4820968c45503d15d80d96
~~~

在本项目根目录运行：

~~~sh
python -m z8cardwav check /private/Z_8_0311.bin
python -m z8cardwav build /private/Z_8_0311.bin build/wav-only --llvm-bin /path/to/llvm/bin
python -m z8cardwav verify /private/Z_8_0311.bin build/wav-only/Z_8_0423.bin --llvm-bin /path/to/llvm/bin
~~~

Windows 的 LLVM 路径示例（按安装位置调整）：

~~~powershell
python -m z8cardwav build D:\private\Z_8_0311.bin build/wav-only --llvm-bin "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\Llvm\x64\bin"
~~~

也可设置 Z8_LLVM_BIN，或将全部 LLVM 工具放进 PATH。输出目录必须不存在。默认版本为 **04.23.w0**，用于区分包含其他功能的 04.23 整合版。可用 --version NN.NN --tag w0 自由指定输出身份，范围 00.00–99.99，不设最低版本，也不要求高于输入版本。双读确认、有限重试和暂存 IO 始终启用，与输出版本号无关。不要用 Python -O。

输出包括完整更新包 Z_8_0423.bin、manifest.json、SHA256SUMS.txt 和 native/ 构建中间文件。它们仅供用户本地使用，**不属于开源发布内容**。verify 从原厂输入重新编译并逐字节比较整包，不依赖输出附带的 manifest。工具不访问相机、不写存储卡；不会自动安装固件。

## 准备与选择 WAV

| 项目 | 要求 |
|---|---|
| 编码 | RIFF WAV，未压缩 16-bit little-endian PCM |
| 采样率和声道 | 48 kHz，立体声 |
| 时长 | 大于 0，最长 1.5 秒；PCM 最多 288,000 字节 |
| 容器大小 | 最多 524,288 字节；解析最多 512 个 chunk |
| 文件名 | 可打印 ASCII，包含 .wav 扩展名最多 111 字符 |
| 存放位置 | 存储卡根目录的 CUSTOM_SOUND 文件夹 |

相机不负责转换格式。可自行使用 FFmpeg 转换：

~~~sh
ffmpeg -i input.wav -ar 48000 -ac 2 -c:a pcm_s16le my_shutter.wav
~~~

超过 1.5 秒请先剪短；上面的命令不剪辑音频。

1. 把自己的 WAV 放入卡根目录的 CUSTOM_SOUND 文件夹。
2. 在设定菜单 → 照相机声音 → 快门音类型中选择 Load WAV from card。
3. 从最多 20 个文件中选择一个；选中后外层类型显示 CUS。选择 A–E 可恢复原厂声音。
4. 选择保存在卡内 M2SND0.CFG / M2SND1.CFG；修改同名 WAV 后应重新选择。

单拍每张从头播放，下一张可打断上一张。C15 使用最多 50ms 开头，其他 Cxx 最多 40ms，连拍停止后剩余段播放一次。每次开机最多缓存 20 种不同内容，每项预留 288,000 字节。持续读取差异、复制校验失败或音频 BUSY 不发布新 PCM、不消耗永久缓存槽。

## 开发与发布

~~~sh
python -m unittest discover -s tests -v
python -m pip install -r requirements-test.txt
python -m z8cardwav.verify_staged build/wav-only/native
python tools/package_source.py --check
python tools/package_source.py --output build/z8-card-wav-v0.1.1-source.zip
~~~

ARM 测试执行编译后的实际指令，需要用户自己的固件构建结果。卡、分配器、音频任务和缓存效果使用测试桩。无需固件的 CI 只执行源码和发布检查。native/ 的 payload、反汇编和 hooks.S 含用户固件派生内容，不要上传。发布工具按 source-manifest.json 的明确清单打包，只分发源码和文档。

开发接口见 [INTEGRATION.md](docs/INTEGRATION.md)。贡献时保留署名和许可，更新源码哈希及验证记录；不要提交固件、音频素材、卡镜像或本地日志。

## 许可

独立工具整体按 [GPL-3.0-only](LICENSE) 发布；z8cardwav 中继承的移植代码保留 GPL-3.0-or-later 标记及原始 [LICENSE](z8cardwav/LICENSE)、[NOTICE](z8cardwav/NOTICE)。许可不授予 Nikon 固件或第三方音频权利。项目与 Nikon 无隶属或背书关系。

## English

A standalone, source-only Z8 C3.11 card WAV shutter-sound toolkit, extracted from the 04.23 implementation. The CLI builds **card WAV only** from your own exact official firmware. Stock A–E sounds remain available. Python 3.10+ and LLVM are required; no other patch modules are needed. Run the check/build/verify commands above. Verification rebuilds the entire output from source and compares it byte for byte. Output firmware numbering is caller-controlled (--version NN.NN, 00.00–99.99), with no minimum or required increase. Confirmation, retry and staged IO remain enabled for every output number.

Use 48 kHz stereo 16-bit PCM RIFF WAV, up to 1.5 seconds, under CUSTOM_SOUND at the card root. Choose Load WAV from card in Camera sounds → Type; a custom selection displays CUS. Source and documentation are distributed; firmware, extracted modules, audio and compiler binaries are excluded. This standalone recipe has offline validation only; it has not been qualified on hardware. See NOTICE and the validation record for provenance, license scope and limits.
