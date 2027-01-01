<a id="zh"></a>

<p align="center">
  <img src="docs/p31n-icon.svg" width="88" height="88" alt="X.Tips P31n" />
</p>

<h1 align="center">P31n ZMK 固件</h1>

<p align="center">
  <strong>X.Tips P31n</strong> 31 键独立 ZMK 固件与交互键位图谱<br />
  <sub>9 层对称键位 · 11 组镜像并击 · USB / 蓝牙 / 鼠标层 / ZMK Studio · Public / Personal 双轨构建</sub>
</p>

<p align="center">
  <strong>简体中文</strong> · <a href="#en">English</a>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <code>nRF52840</code> · <code>ZMK</code> · <code>31-Key</code> · <code>MIT</code>
</p>

---

X.Tips P31n 的独立固件仓库。键位迁自 [ZMK-Keyboard 的 `334a632`](https://github.com/xhugoliu/ZMK-Keyboard/commit/334a632752b5630e106b55c85fee9d2239b1a93a)，硬件定义来自 [X.Tips](https://github.com/X-Tips/ZMK-Keyboard/tree/main/p31n)。

- 改键位和并击组合时编辑 [p31n.keymap](boards/shields/p31n/p31n.keymap)，随后运行 `python3 scripts/render_keymap.py` 同步更新键位图谱。
- 改固件选项时编辑 [p31n.conf](boards/shields/p31n/p31n.conf)。当前支持 USB、蓝牙、鼠标层和 ZMK Studio。
- [West 清单](config/west.yml)固定 ZMK、Zephyr 和 P31n 构建所需模块的提交。工作流固定 ZMK 的构建容器，构建时自动拉取依赖。

## 键位图谱

- **在线交互版**：[xhugoliu.github.io/p31n](https://xhugoliu.github.io/p31n/)（支持 `0–8`/`C`/`A` 快捷键切层与全览、对称并击连线高亮、浅色纸面/深色石墨主题、中英切换与 ZMK 绑定速查；本地也可直接打开 [docs/index.html](docs/index.html)）。
- **静态矢量图**：下方为明暗自适应 SVG，便于在仓库页面直接预览。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/keymap-overview-dark.svg">
  <img alt="P31n 默认层与对称并击键位图谱" src="docs/keymap-overview-light.svg">
</picture>

<details>
<summary>展开查看 L1–L8 各层键位</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/keymap-layers-dark.svg">
  <img alt="P31n L1-L8 各层键位图谱" src="docs/keymap-layers-light.svg">
</picture>

</details>

修改 [p31n.keymap](boards/shields/p31n/p31n.keymap) 后运行 `python3 scripts/render_keymap.py` 即可重新生成 `docs/` 下的矢量图与交互页面（`--check` 可检查是否同步）。

## 蓝牙遥测

配套 macOS 应用可通过蓝牙采集物理按键事件，查看按键次数、时长和热力图。[P31n Insight](https://github.com/xhugoliu/p31n-insight)

固件默认关闭遥测。使用 Insight 前，将 `p31n.conf` 中的 `CONFIG_P31N_TELEMETRY` 改为 `y`，再按下文构建并刷机。[遥测模块](modules/p31n-telemetry)

## 云端构建

在 [Actions → Build P31n firmware](https://github.com/xhugoliu/p31n/actions/workflows/build.yml) 查看产物。

| 固件 | 触发方式 | 下载的文件 |
| --- | --- | --- |
| 公开版 | 推送到 `main`，或点 **Run workflow** 选择 `public` | `p31n-public.uf2` |
| 个人版 | 在 `main` 点 **Run workflow** 并选择 `personal` | `p31n-personal.uf2.age` |

在成功运行的 **Artifacts** 区下载 ZIP 并解压。公开版使用占位宏，可以直接刷机。个人版用 [age](https://github.com/FiloSottile/age) 解密后再刷：

```sh
age -d -i ~/.config/p31n/age-key.txt -o p31n-personal.uf2 p31n-personal.uf2.age
```

可以在任何装有 age 的设备上解密，把 `-i` 改为你的私钥路径即可。

## 换电脑

- 公开版直接从 Actions 下载 ZIP，解压后按下文刷机。如果产物已过期，仓库维护者可以重新运行 `public` 构建。
- 个人版在新电脑安装 [age](https://github.com/FiloSottile/age#installation)，从备份恢复 age 私钥。当前 Mac 的默认路径是 `~/.config/p31n/age-key.txt`。继续使用同一个 GitHub 仓库即可，构建时会读取 `firmware` 环境里已有的宏 Secret。
- 如果丢失私钥，按下文生成新密钥并提交替换后的公钥，再运行一次 `personal`。已有的加密产物仍需要原私钥。

## 配置个人版

初次配置或迁移到自己的仓库时，生成 age 密钥，将公钥写入 `.github/p31n-age-recipients.txt` 并提交。私钥保存在仓库外并自行备份。

```sh
mkdir -p ~/.config/p31n
age-keygen -o ~/.config/p31n/age-key.txt
age-keygen -y ~/.config/p31n/age-key.txt > .github/p31n-age-recipients.txt
```

把原始 `p31n-local-macros.dtsi` 文件编码后存入 `firmware` 环境的 `P31N_LOCAL_MACROS_B64` Secret。该环境的部署分支设为 `main`。

```sh
base64 < /path/to/p31n-local-macros.dtsi | tr -d '\n' |
  gh secret set P31N_LOCAL_MACROS_B64 --env firmware
```

个人构建在 runner 上临时还原宏并加密固件。解密得到的 UF2 含个人宏，请保存在自己的设备上。

## 刷机

1. 用 USB 连接 P31n，按住底排中央 1.5u 键，再按顶排 O 位置进入 bootloader。如果组合键不可用，按 [X.Tips 的说明](https://github.com/X-Tips/ZMK-Keyboard/tree/main/p31n)打开后盖，快速短接 Reset 和 GND 两次。
2. 把 `.uf2` 拖进新出现的 `NICENANO` 磁盘。写入完成后，磁盘会消失，键盘会重启为 `X.P31n Keyboard`。macOS 命令行可用 `cp -X p31n-public.uf2 /Volumes/NICENANO/`，刷个人版时替换文件名。
3. 如果键盘曾通过 ZMK Studio 保存键位，且希望恢复为固件里的键位，在 Studio 中重置键位设置。

有本地 ZMK 工具链时，也可以直接运行 `./scripts/build.sh public`，产物位于 `dist/`。

## 许可证

本仓库源码与键位配置采用 [MIT](./LICENSE) 许可；构建时通过 `config/west.yml` 拉取的上游依赖（如 MIT 许可的 ZMK、Apache-2.0 许可的 Zephyr 等）沿用各自许可证。

---

<a id="en"></a>

<p align="center">
  <img src="docs/p31n-icon.svg" width="88" height="88" alt="X.Tips P31n" />
</p>

<h1 align="center">P31n ZMK Firmware</h1>

<p align="center">
  Standalone ZMK firmware and interactive keymap reference for <strong>X.Tips P31n</strong><br />
  <sub>9-Layer Layout · 11 Mirror Combos · USB / BLE / Mouse / ZMK Studio · Public &amp; Personal Builds</sub>
</p>

<p align="center">
  <a href="#zh">简体中文</a> · <strong>English</strong>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <code>nRF52840</code> · <code>ZMK</code> · <code>31-Key</code> · <code>MIT</code>
</p>

---

Standalone ZMK firmware repository for the X.Tips P31n keyboard. Keymap migrated from [ZMK-Keyboard `334a632`](https://github.com/xhugoliu/ZMK-Keyboard/commit/334a632752b5630e106b55c85fee9d2239b1a93a); hardware definitions come from [X.Tips](https://github.com/X-Tips/ZMK-Keyboard/tree/main/p31n).

- Edit [p31n.keymap](boards/shields/p31n/p31n.keymap) for key bindings and combos, then run `python3 scripts/render_keymap.py` to keep the keymap visuals in sync.
- Edit [p31n.conf](boards/shields/p31n/p31n.conf) for firmware options. Supports USB, Bluetooth, mouse layer, and ZMK Studio.
- The [West manifest](config/west.yml) pins exact commits for ZMK, Zephyr, and required P31n modules. GitHub Actions uses a pinned ZMK build container and fetches dependencies automatically.

## Keymap Diagrams

- **Interactive web view**: [xhugoliu.github.io/p31n](https://xhugoliu.github.io/p31n/?lang=en) (supports `0–8`/`C`/`A` layer & overview shortcuts, mirror combo arc highlights, Light Paper / Dark Graphite themes, EN/ZH toggle, and ZMK binding lookup; can also be opened locally at [docs/index.html](docs/index.html)).
- **Static vector diagrams**: Adaptive light/dark SVGs below for direct preview on GitHub.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/keymap-overview-en-dark.svg">
  <img alt="P31n default layer and symmetric combos keymap" src="docs/keymap-overview-en-light.svg">
</picture>

<details>
<summary>Expand to view layers L1–L8</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/keymap-layers-en-dark.svg">
  <img alt="P31n L1-L8 layers keymap" src="docs/keymap-layers-en-light.svg">
</picture>

</details>

After editing [p31n.keymap](boards/shields/p31n/p31n.keymap), run `python3 scripts/render_keymap.py` to regenerate the SVGs and interactive page under `docs/` (pass `--check` to verify sync).

## Bluetooth Telemetry

The companion macOS app collects physical key events over Bluetooth for key counts, hold durations, and heatmaps: [P31n Insight](https://github.com/xhugoliu/p31n-insight).

Telemetry is disabled by default. Before using Insight, set `CONFIG_P31N_TELEMETRY=y` in `p31n.conf`, then build and flash as described below. [Telemetry module](modules/p31n-telemetry)

## Cloud Builds

Check build artifacts in [Actions → Build P31n firmware](https://github.com/xhugoliu/p31n/actions/workflows/build.yml).

| Build | Trigger | Downloaded File |
| --- | --- | --- |
| Public | Push to `main`, or click **Run workflow** with `public` | `p31n-public.uf2` |
| Personal | Click **Run workflow** on `main` with `personal` | `p31n-personal.uf2.age` |

Download and extract the ZIP from **Artifacts** on a successful run. The public build uses placeholder macros and can be flashed directly. Decrypt the personal build with [age](https://github.com/FiloSottile/age) before flashing:

```sh
age -d -i ~/.config/p31n/age-key.txt -o p31n-personal.uf2 p31n-personal.uf2.age
```

You can decrypt on any machine with `age` installed by passing your private key path to `-i`.

## Switching Computers

- **Public build**: Download the ZIP from Actions, extract it, and flash as below. If artifacts have expired, re-run the `public` workflow.
- **Personal build**: Install [age](https://github.com/FiloSottile/age#installation) on the new machine and restore your private key from backup (default path on this Mac: `~/.config/p31n/age-key.txt`). Keep using the same GitHub repository; builds read the existing macro secret in the `firmware` environment.
- If you lose the private key, generate a new key pair as shown below, commit the updated public key, and run `personal` again. Previously encrypted artifacts still require the original private key.

## Personal Build Setup

For initial setup or migrating to your own repository, generate an age key pair and commit the public key to `.github/p31n-age-recipients.txt`. Keep the private key outside the repo and back it up separately.

```sh
mkdir -p ~/.config/p31n
age-keygen -o ~/.config/p31n/age-key.txt
age-keygen -y ~/.config/p31n/age-key.txt > .github/p31n-age-recipients.txt
```

Base64-encode your original `p31n-local-macros.dtsi` and store it in the `P31N_LOCAL_MACROS_B64` secret under the `firmware` environment (deployment branch set to `main`).

```sh
base64 < /path/to/p31n-local-macros.dtsi | tr -d '\n' |
  gh secret set P31N_LOCAL_MACROS_B64 --env firmware
```

Personal builds temporarily restore local macros on the runner and encrypt the resulting firmware. Keep the decrypted UF2 (which contains your personal macros) on your own devices.

## Flashing

1. Connect P31n via USB, hold the bottom-center 1.5u key, and tap the top-row `O` position to enter the bootloader. If the key combo does not work, open the back cover per [X.Tips instructions](https://github.com/X-Tips/ZMK-Keyboard/tree/main/p31n) and short Reset to GND twice quickly.
2. Drag the `.uf2` file onto the newly mounted `NICENANO` drive. Once flashing finishes, the drive disappears and the keyboard reboots as `X.P31n Keyboard`. On macOS CLI, run `cp -X p31n-public.uf2 /Volumes/NICENANO/` (substitute the filename for the personal build).
3. If you previously saved keymap overrides in ZMK Studio and want to revert to the compiled firmware layout, reset settings inside Studio.

With a local ZMK toolchain, you can also run `./scripts/build.sh public` directly; outputs are written to `dist/`.

## License

Repository source code and keymap configuration are licensed under [MIT](./LICENSE). Upstream build dependencies fetched via `config/west.yml` (such as ZMK under MIT and Zephyr under Apache-2.0) retain their respective licenses.
