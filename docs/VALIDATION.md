# 验证记录

日期：2026-11-05。对象：本独立项目 0.1.0 的 WAV-only 配方，默认输出身份 04.23.w0。

- 从精确原厂 C3.11 完整包构建通过，输出只启用卡内 WAV。
- 逐字节审计原始 EG：除三处版本字段与声明的 WAV 挂钩窗口外，所有原始字节不变。追加区为现场读取的菜单结构、自编译代码和版本尾部。
- 完整封包回读通过：目录、长度、模块 CRC、包 CRC/SHA1；另外四个模块逐字节不变。
- 独立命令从官方输入重新编译；与候选完整包逐字节一致。
- 实际编译的 ARM64：27 项集成测试、13 项暂存与 IO 回归全部通过。
- 9 项独立工具及发布保护测试通过，包括未知固件拒绝、旧版本保护、二进制／路径穿越拒绝、清单外文件排除和不覆盖归档。

输入、输出及编译器的准确标识见 [validation.json](validation.json)。固件 C 源文件与提取前完全相同。独立 CLI、容器导入与打包工具为本次拆分新增。

## 可复现命令

~~~sh
python -m z8cardwav build /private/Z_8_0311.bin build/wav-only --llvm-bin /path/to/llvm/bin
python -m z8cardwav verify /private/Z_8_0311.bin build/wav-only/Z_8_0423.bin --llvm-bin /path/to/llvm/bin
python -m z8cardwav.verify_staged build/wav-only/native
python -m unittest discover -s tests -v
python tools/package_source.py --check
~~~

ARM 集成覆盖菜单选择、36 种语言的标签、文件读写包装、A–E 回退、持久化、20 项缓存、慢门、连拍停止余段、回调回收、读取错误、双读差异与有限重试。专项回归覆盖失败不耗槽、PCM 不可变、复制回读、对齐独立 IO、短读、错误边界和哈希碰撞下的完整字节比较。

## 边界

卡枚举、底层文件系统、分配器、缓存维护效果、音频任务、绘制与部分设置使用测试桩。DMA 双视图测试是合成模型，不证明真实相机的缓存行为。本次没有执行完整 QEMU、实际写卡、刷机或相机拍摄。

原整合 04.23 曾有维护者对首次选择 CUS 和首张无杂音的有限反馈；它不是本独立 WAV-only 配方的实机记录，不据此宣称本独立固件获得实机资格。不同编译器的输出可能不同，变更后必须重新验证。

发布内容限定为源码、许可证、哈希与说明。构建结果和本地 ARM 测试日志留在忽略的 build/ 下。
