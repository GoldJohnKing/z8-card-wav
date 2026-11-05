# 独立模块接口

CLI 推荐从官方完整更新包构建，入口为 python -m z8cardwav。build 和 verify 只依赖本包与 Python 标准库；原工程的 z8prores、z8log3g10、z8vaassist 等目录均不需要。

## Python API

~~~python
from z8cardwav.cli import build, verify

build('Z_8_0311.bin', 'build/wav-only', llvm='/path/to/llvm/bin')
verify('Z_8_0311.bin', 'build/wav-only/Z_8_0423.bin', llvm='/path/to/llvm/bin')
~~~

此接口仅接受精确原厂 C3.11 包，主动拒绝其他输入与已修改固件。

## 与已有固件工程整合

低层 builder.build(stock_eg_path, new_output_dir, base_module=base_eg_path, llvm=llvm_bin, tail=b'Ver.04.23.w0\0') 接受含 CRC 的原厂 EG 与等长基底 EG。stock EG SHA256 必须为 f85e0138e2f5e660ece8560de62e0d12cb795e0e14983e50f20b61dce906c46c。

调用者必须先自行验证基底、版本标记、修改范围和内存布局。它不能只凭 CRC 判断任意基底安全，也不保证与第三方挂钩兼容。已修改声音路径的基底或增长到注入区的基底会被局部冲突检查拒绝；其他功能需要调用者做整体冲突与重建验证。

本独立 CLI 不开放任意基底参数。它仅在原厂 EG 上修改三处版本字段及 CRC，然后调用低层 builder；其后的独立审计比较全部原始字节，确保除版本字段和声明的 WAV 补丁窗口外保持一致。追加区包含现场复制的菜单资源、自编译代码及尾部版本。外层 pack/unpack 验证目录、长度、SHA1、CRC 以及另外四个模块逐字节不变。

stack.stack(stock_eg, base_eg, llvm=..., keep=...) 保留整合接口，版本取自基底固定尾部。CLI 和低层 builder 均始终启用 M2_CONFIRM_IMPORT、M2_CONFIRM_RETRY、M2_STAGED_CONFIRM，不根据输出版本号切换功能。输出身份由集成者决定，CLI 接受 00.00–99.99，不要求高于输入；例如 --version 03.11 --tag w0。原厂 C3.11 输入校验识别的是已适配的布局，与输出版本命名相互独立。

## 构建中间产物

native/ 中保留编译命令、record-layouts.txt、symbols.txt、adapter.elf、adapter.bin、payload.bin 与 patched-eg.bi，用于本地 ARM 验证。hooks.S、反汇编和镜像含从用户固件读出的内容，不能作为源码包发布。

本次未更改固件 C 实现。修改 C 源码时，应审阅差异、更新 source-provenance.json 中相应 adapted_sha256，再更新 source-manifest.json；原始提取哈希记录不要覆盖。编译器变化后须重新运行构建、重建验证和 ARM 回归。
