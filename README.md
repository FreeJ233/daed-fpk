# daed FPK for fnOS

把 [daed](https://github.com/daeuniverse/daed)（dae 的 Web 管理面板，内置 dae 核心与 dae-wing）打包成飞牛 fnOS 可安装的 `.fpk` 应用包。

> 说明：飞牛 fnOS 的应用包格式是 **`.fpk`**（不是 `.ipk`）。本仓库复用上游官方 release 的 `.deb` 二进制，不重新编译源码，构建快、可复现；同时产出 **arm（OECT 等 ARM64 设备）** 和 **x86（x86_64 设备）** 两个包。

## 测试状态

| 设备 / 架构 | fnOS 版本 | 状态 |
| --- | --- | --- |
| OECT（RK3566，arm64） | 1.2.1202 | ✅ **已实测**：安装、启动、桌面入口/2023 面板访问、日常使用均正常 |
| 其它 ARM64 设备 | - | ⚠️ 未测试，需自行测试（内核需满足下方前置条件） |
| x86_64 设备 | - | ⚠️ 未测试，仅按同一流程打包，需自行测试 |

> 除 OECT 外，其它版本/设备没有实机验证过，安装使用前请自行确认内核 BTF/eBPF 满足要求，并做好网络异常时的回退准备（应用中心「停止」或 `/var/apps/daed/cmd/main stop`）。

## 前置条件

- 设备内核 ≥ 5.17，且开启 eBPF / BTF（`/sys/kernel/btf` 存在）。安装脚本 `cmd/install_init` 会先检查 BTF。
- daed 需要以 **root** 权限运行（挂载 eBPF/TC 程序），因此 `fpk/config/privilege` 设置为 `run-as: root`。
- 默认 Web 管理端口：`2023`（与 fnOS 管理端口 5000/5001 不冲突）。

## 仓库结构

```text
.github/workflows/build-fpk.yml   # GitHub Actions：定时检测更新 + arm/x86 构建 + 更新日志 + Release
scripts/check_update.py           # 检测上游新版本（detect job）
scripts/update_changelog.py       # 生成 CHANGELOG 条目、release-notes.md 并回写 manifest（publish job）
scripts/build-fpk.sh              # 本地构建脚本（Linux / macOS / WSL）
CHANGELOG.md                      # 打包版本的更新日志（CI 自动追加）
fpk/
├── manifest                      # 应用清单（版本/平台/发布者在 CI 中自动填充）
├── ICON.PNG / ICON_256.PNG       # 应用图标（CI 中从官方 deb 提取）
├── config/privilege              # run-as: root
├── config/resource               # 最小资源声明
├── cmd/main                      # start / stop / status
├── cmd/install_init              # 安装前检查 BTF
├── cmd/install_callback          # 安装后初始化 geoip/geosite
├── cmd/upgrade_callback          # 升级后补齐 geoip/geosite
├── wizard/install                # 安装提示
├── wizard/config                 # 运行设置提示
└── app/
    ├── bin/daed                  # CI 从官方 deb 提取（不入库）
    ├── share/geo*.dat            # CI 从官方 deb 提取（不入库）
    └── ui/                       # 桌面入口与图标
```

## 自动检测上游更新

工作流 `.github/workflows/build-fpk.yml` 已内置定时任务，会自动跟随 daed 上游发版：

- **触发时间**：每天 UTC 22:00（北京时间 06:00）自动检测 `daeuniverse/daed` 的最新 Release。
- **检测**（`detect` job）：调用 `scripts/check_update.py` 读取上游最新 tag，与 `fpk/manifest` 当前 `version` 比较；
  - 有新版本 → 继续构建；无变化 → 本次直接跳过构建，什么都不做；
  - 同时检查上游是否包含 `installer-daed-linux-arm64.deb` 和 `installer-daed-linux-x86_64.deb`，缺资产则直接报错提示。
- **构建**（`build` job）：arm / x86 双架构分别打包，产出 `daed-arm-<版本>.fpk`、`daed-x86-<版本>.fpk` 与 `.sha256`。
- **同步更新**（`publish` job）：
  1. 回写 `fpk/manifest` 的 `version`、`changelog`；
  2. 在 `CHANGELOG.md` 顶部追加该版本更新日志（含上游发布时间、上游 release 链接与更新说明）；
  3. 生成 `release-notes.md` 作为 Release 正文；
  4. 以 `github-actions[bot]` 身份自动提交到默认分支；
  5. 创建/更新 GitHub Release：标签 `v<版本>`，附上两个 `.fpk`、`.sha256` 与 `release-notes.md`。

手动触发（**Actions → Build daed FPK for fnOS → Run workflow**）：

- `daed_version` 留空：同定时任务，自动检测最新版本，只有检测到新版本才构建；
- `daed_version` 填版本（如 `v2.1.1`）：强制用该版本重新构建；
- `create_release`：手动触发时是否发布 Release（默认勾选）。

推送 `v*` 标签或推送到 `main` 也会触发构建；标签推送会发布/更新对应 Release，普通 push 只产出 Actions Artifacts。

> 小提示：GitHub 会在仓库连续 60 天没有任何活动后暂停 `schedule` 定时工作流，向仓库推一次提交或手动 Run workflow 即可恢复。daed 上游仓库已于 2026-09-24 归档，除非上游重新发版，否则定时任务通常会判定「无新版本」并跳过。

## 手动构建

```bash
git init
git add .
git commit -m "init daed fpk for fnOS"
git branch -M main
git remote add origin https://github.com/<你的用户名>/daed-fpk.git
git push -u origin main
```

在 Linux / macOS / WSL 本地构建：

```bash
DAED_VERSION=v2.1.1 ./scripts/build-fpk.sh arm64
# 或 x86_64
DAED_VERSION=v2.1.1 ./scripts/build-fpk.sh x86_64
```

Windows 上建议直接用 GitHub Actions；也可以下载 `fnpack-1.2.3-windows-amd64` 手动打包。

## 安装与首次使用

1. 在 fnOS **应用中心 → 安装（本地安装）** 选择对应架构的 `.fpk`。
2. 安装后在桌面打开 **daed** 图标，或访问 `http://<NAS_IP>:2023`。
3. 首次访问按提示创建管理员账号，然后添加订阅、配置路由规则和 DNS。
4. 日常启停可在应用中心操作；命令行也可用：

   ```bash
   /var/apps/daed/cmd/main status
   /var/apps/daed/cmd/main stop
   /var/apps/daed/cmd/main start
   ```

## 下载地址

到本仓库的 **Releases** 页面下载对应架构的 `.fpk`（`daed-arm-<版本>.fpk` 对应 OECT 等 ARM64 设备）。

## 数据与排错

- 配置目录：`/var/apps/daed/etc`（即 `$TRIM_PKGETC`，对应 `/vol*/@appconf/daed`），`daed run -c` 指向这里，升级不丢配置。
- 规则数据：`geoip.dat` / `geosite.dat` 首次安装/启动时从 `app/share/` 复制到配置目录；`cmd/main` 通过 `DAE_LOCATION_ASSET` 指向配置目录。想更新规则库，停掉应用后替换 `/var/apps/daed/etc/geoip.dat` 与 `geosite.dat` 即可。
- 运行日志：`/var/apps/daed/var/info.log`（即 `$TRIM_PKGVAR/info.log`）。
- 若通过 `https://` 访问 fnOS 桌面，图标入口以新标签页打开 `http://<NAS_IP>:2023`，避免 iframe 混合内容被浏览器拦截。
- 若 dae 规则配置错误导致网络异常，通过 SSH 执行 `/var/apps/daed/cmd/main stop`，或在应用中心点「停止」即可恢复。

## 安装时提示「未经验证应用安全提示」怎么办

这是 fnOS 1.2.1202 对**未签名** `.fpk` 的正常安全确认（文案：「该安装文件缺少可信签名信息，无法确认来源和完整性」，应用中心日志会记录 `signatureStatus=unsigned` / `manual package installation authorized`），不是安装失败：点弹窗里的「同意」即可继续安装并正常使用。

想减少这个提示，可以给包签名（可选，不影响功能和上架之外的使用）：

1. 在飞牛开发者中心申请并激活开发者账号，用 OpenSSL 生成私钥和 CSR：

   ```bash
   openssl req -new -newkey rsa:2048 -nodes -keyout developer.key -out developer.csr -subj "/CN=fnOS Development/O=fnOS/OU=P1"
   ```

2. 在开发者中心上传 `developer.csr`，签发后下载 `developer.crt`。
3. 把两个文件转成 base64 单行文本，存到仓库 **Settings → Secrets → Actions**：
   - `FNPACK_KEY_B64`：`developer.key` 的 base64
   - `FNPACK_CERT_B64`：`developer.crt` 的 base64

   PowerShell 示例：

   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes('D:\signing\developer.key'))
   [Convert]::ToBase64String([IO.File]::ReadAllBytes('D:\signing\developer.crt'))
   ```

4. 工作流检测到两个 Secret 后会自动改用 fnpack 1.3.4 + `fnpack build --key --cert` 出签名包；没有配置时依旧走 fnpack 1.2.3 的无签名包。私钥只存在 Secrets 里，不要提交进仓库或放进 `.fpk`。

> 说明：未上架应用中心前，手动安装签名包仍可能看到「未知发布者」类提示，且签名校验需要 NAS 能联网；只有正式上架应用中心才会完全没有提示（daed 需 root 运行，一般不适合上架，自用签名或无签名点「同意」即可）。

## 版本与许可

- 上游：`daeuniverse/daed`（已于 2026-09-24 归档，最新稳定版 `v2.1.1`）。本包跟随上游 release 版本，不自行维护源码。
- 许可：daed 前端 MIT，dae-wing / dae 核心 AGPL-3.0；详见上游仓库。
