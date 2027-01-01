# P31n ZMK Firmware — Agent Guide

X.Tips P31n（`nrfmicro/nrf52840/zmk`）独立 ZMK 固件仓库，含 31 键键位、GitHub Pages 键位图谱、public/personal 双轨构建及可选蓝牙遥测模块。

## 代码地图

```text
boards/shields/p31n/
├── p31n.keymap              # 31 键键位、L0–L8 层与并击唯一事实源
├── p31n.conf                # Kconfig（USB/BLE/鼠标层/Studio/遥测开关）
├── p31n.overlay / p31n-layouts.dtsi  # 矩阵 transform（pos 25 为中央 1.5u 键）与布局
├── p31n-macros.dtsi         # 公开占位宏；P31N_PERSONAL_BUILD 时引入本地私密宏
└── p31n.yml / Kconfig.*     # Shield 元数据与蓝牙名称（X.P31n Keyboard）
config/west.yml              # 固定 ZMK、Zephyr、Studio 与 HAL 提交
modules/p31n-telemetry/      # 外部 ZMK 遥测模块（不改 ZMK 上游）
├── telemetry.c / replay_filter.h / tests/replay_filter_test.c
└── Kconfig / CMakeLists.txt / README.md
scripts/
├── render_keymap.py         # 由 p31n.keymap 生成 docs/ SVG 与交互页（支持 --check）
└── build.sh                 # 构建 public/personal 固件并校验 Kconfig 与 DTS
docs/                        # GitHub Pages 生成产物（index.html、中英明暗 SVG、徽标、.nojekyll）
.github/workflows/build.yml  # 固定 ZMK 容器 CI；公钥在 .github/p31n-age-recipients.txt
```

## 不可打破的硬边界

1. **键位图谱同步**：修改 `boards/shields/p31n/p31n.keymap`（或 `p31n-macros.dtsi`）后**必须**运行 `python3 scripts/render_keymap.py` 并以 `--check` 校验通过；禁止手改 `docs/` 生成文件。
2. **默认关闭遥测**：`boards/shields/p31n/p31n.conf` 保持 `CONFIG_P31N_TELEMETRY=n`；`scripts/build.sh` 会校验编译产物与 `p31n.conf` 一致。
3. **私密宏与密钥隔离**：绝不提交 `p31n-local-macros.dtsi`、明文 `p31n-personal.uf2` 或 age 私钥；仅公钥 `.github/p31n-age-recipients.txt` 入库，CI 个人宏来自 `firmware` 环境的 `P31N_LOCAL_MACROS_B64`。
4. **遥测非阻塞**：`telemetry.c` 链接入 `app` 早于 combo/hold-tap，回调必须返回 `ZMK_EV_EVENT_BUBBLE`、入队用 `K_NO_WAIT`、先去重再编序号，并由独立低优先级线程发 GATT 通知。
5. **跨仓库协议同步**：改动 GATT UUID（`A0310000`/`A0310001`/`A0310002-5B5A-4B4D-9A6E-5033314E0001`）、20B 事件包或 32B 状态包时，必须同步更新 `xhugoliu/p31n-insight` 的 `protocol.json`、`docs/protocol.md` 与解析代码。
6. **零本机路径泄漏**：文档与配置禁止包含含个人用户名的绝对路径。

## 验证命令

```sh
# 1. 键位图谱同步检查（改 keymap 后先无参重新生成）
python3 scripts/render_keymap.py --check

# 2. 遥测去重 C 回归测试
cc -std=c11 -Wall -Wextra -Werror -I modules/p31n-telemetry \
  modules/p31n-telemetry/tests/replay_filter_test.c -o /tmp/p31n-replay-test && \
  /tmp/p31n-replay-test

# 3. 公开固件构建（需本地 ZMK west 工具链或 ZMK 构建容器，产物在 dist/）
./scripts/build.sh public
```

## 深入参考

- [README.md](README.md) — 双语构建、age 解密与刷机流程
- [modules/p31n-telemetry/README.md](modules/p31n-telemetry/README.md) — 蓝牙遥测行为与协议速查
