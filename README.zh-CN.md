# agyx

[English](README.md) | 简体中文

在同一系统用户下并行使用多个 Google 账号运行官方 Antigravity CLI（`agy`，支持 macOS 与 Linux）。每个 profile 拥有独立的登录凭据与应用设置，同时保持**真实 `HOME`** 并共享对话记录、历史、`brain`、`skills` 和 MCP 配置；原生裸 `agy` 与系统钥匙串完全不受影响。

纯 POSIX `sh` 实现，零运行时依赖。

![agyx](assets/demo.svg)

## 安装

先安装[官方 `agy`](https://antigravity.google/docs/cli/overview)（`>= 1.5.16`），再下载本仓库并执行安装脚本：

```sh
# 1. 安装官方 agy（>= 1.5.16）
curl -fsSL https://antigravity.google/cli/install.sh | bash

# 2. 下载本仓库并安装 agyx
git clone https://github.com/xucongyong/agyx.git
cd agyx
sh scripts/install.sh
```

安装脚本会把 `bin/` 与 `runtime/` 复制到 `~/.local/lib/agyx`，并创建软链接 `~/.local/bin/agyx`（若 `~/.local/bin` 不在 `PATH` 里请自行加入；agyx 从不修改 Shell 启动文件）。如果想把命令链接到自定义目录（例如 `~/.bin`），可运行：

```sh
sh scripts/install.sh --bin-dir "$HOME/.bin"
```

日后升级只需拉取最新代码并重新执行安装脚本即可（绝不触碰 `~/.local/share/agyx` 账号数据；`agyx update` 会原样透传为 `agy update`）：

```sh
cd agyx
git pull
sh scripts/install.sh
```

## 使用

```sh
agyx profile login work            # 创建 profile 并登录（首个登录自动设为默认）
agyx profile login personal
agyx profile default work          # 查看或切换默认 profile
agyx profile list                  # 查看所有 profile 及其登录账号
agyx profile usage                 # 查看默认 profile 的用量额度
agyx profile usage personal        # 查看指定 profile 的用量额度
agyx profile usage --all --json    # 并行查询所有 profile 的额度，输出 JSON
agyx profile current               # 查看启动时会用哪个 profile
agyx profile rename personal me    # 原地重命名 profile，保留登录状态（别名：mv）
agyx profile remove personal       # 将指定 profile 移入废纸篓（别名：rm）

agyx                               # 启动 5 小时额度最多的 profile（自动）
agyx -y                            # 自动选号并带 --dangerously-skip-permissions（别名：--yolo）
agyx -y -c                         # 恢复最近对话 + 跳过权限确认
agyx --profile work -y -c          # 指定账号 + 跳过权限（-y 写在 --profile 前也可以）
AGYX_AUTO=0 agyx                   # 关闭自动选择，启动默认 profile
agyx --profile personal -p "hi"    # 指定 profile 运行
agyx --profile work -c             # 恢复最近一次对话
agyx --profile work -r <id>        # 按 ID 恢复指定对话
AGYX_PROFILE=work agyx models      # 通过环境变量指定 profile

agyx -h                            # 查看 agyx 帮助（含自动选号与 -y/--yolo 说明）
agyx doctor                        # 检查安装状态、目录权限与软链
agyx uninstall                     # 将数据移入废纸篓并卸载 agyx
```

选择优先级：前置 `--profile NAME` > `AGYX_PROFILE` > 自动（5 小时额度最多）> 默认 profile。名称需匹配 `[a-z][a-z0-9_-]{0,31}`（`profile`、`doctor`、`uninstall` 为保留字）；前置 `-y` / `--yolo` 会展开为 `agy` 的 `--dangerously-skip-permissions`，其余参数原样透传给 `agy`。`agyx profile usage` 跑的是 agy 的 `/usage`。

### 跳过权限简写（`-y` / `--yolo`）

不改动官方 `agy` 二进制，启动时在顶层启动参数任意位置传 `-y` 或 `--yolo` 即可简写 `--dangerously-skip-permissions`：

- `agyx -y`、`agyx -y -c`、`agyx -c -y`、`agyx --yolo -c`、`agyx --profile work -c -y`、`agyx -y --profile work -c` 都会自动展开为 `--dangerously-skip-permissions`；
- 如果参数里已经带了 `--dangerously-skip-permissions`，会自动去重；
- 不会误改带值参数的值（如 `agyx -p "-y"`）、`--` 之后的参数（如 `agyx -- -y`、`agyx -c -- -y`）或子命令参数（如 `agyx mcp ...`）；
- 与管理子命令上的 `-y`（`--yes` 跳过确认，如 `agyx profile remove NAME -y`、`agyx uninstall -y`）互不冲突。

### 按额度自动选择

不带 `--profile`、也没有 `AGYX_PROFILE` 时，`agyx` 会先跑一次 `usage --all`（每个已登录 profile 起一次 agy，约 7–10 秒），挑 **`Gemini Models` / `Five Hour Limit Remaining` 百分比最高**的那个启动：

- 只认 5 小时窗口，不看 weekly，也不看 `Claude and GPT models`；
- 0% 的 profile 直接跳过（开不了工）；全部为 0 或查询/解析失败时，回落到默认 profile；
- 并列时用默认 profile，避免每次飘；
- `--profile NAME` 和 `AGYX_PROFILE` 永远优先，`AGYX_AUTO=0` 完全关闭该行为；
- 启动时先把 `usage --all` 的整张表打到 stderr，用 `<== Gemini 5h highest` 标出胜出行，同时列出查询失败/认证过期的账号、对应邮箱与处理建议（区分重登与网络/代理异常），末尾一行 `picked NAME (email, ...)` 给出结论；显式传 `--profile` 会跳过查询；
- 单账号 `/usage` 探测默认 25 秒超时（`AGYX_USAGE_TIMEOUT=25`，设 `0` 关闭），防止某个卡在验证或代理异常的号拖死所有账号；
- 交互终端启动时会打印 `agyx: using profile NAME (email)` 并同步设置终端标签页/窗口标题，哪怕 `agy` 全屏清屏后才弹浏览器验证，抬头看标题栏就能一眼认出是哪个号；
- `agyx profile current` 会按同一规则报告（`--json` 里 `"source":"auto"`）。

### Agentic IDE 与多路复用器（Herdr、Zed、JetBrains、T3 Code）

将工具的 `agy` 可执行路径设为 `~/.local/share/agyx/agy`（升级后仍保持稳定的 shim 入口）。可通过环境变量 `AGYX_PROFILE=work` 或在 `agy` / `agy acp` 参数前加 `--profile work` 指定账号；未指定时按 5 小时额度自动选择（`AGYX_AUTO=0` 则用默认 profile）。

### 给 AI agent 和脚本用

- `profile list | current | default | usage | remove` 和 `doctor` 支持 `--json`，stdout 只输出一个 JSON；失败时输出 `{"ok":false,"error":{"code","message","hint"}}`。不加 `--json` 时 stdout 只放数据，提示一律走 stderr。
- 退出码：`0` 成功，`1` 出错（或 `doctor` 发现问题），`2` 用法错误，`3` 未初始化 / 没有或不存在该 profile，`4` 未登录，`5` 需要人来操作（终端或浏览器登录）。
- 没有终端时绝不等待输入：需要确认的操作直接以 `5` 退出，除非加 `--yes`（或 `AGYX_ASSUME_YES=1`）。`agyx profile login` 始终需要人来完成。
- `agyx profile usage --all --json` 并行查询所有已登录 profile（约 10 秒）：`[{"profile","ok","limits":[{"group","window":"5h|weekly","remaining","resets_at"}]}]`。
- 每个子命令都有 `--help`，写明 JSON 结构和退出码，例如 `agyx profile usage --help`。

## 工作原理与路径

- **数据目录（`${AGYX_DATA_DIR:-~/.local/share/agyx}`）**：首次写入前询问一次确认（脚本可设 `AGYX_ASSUME_YES=1` 跳过），仅存放 `agy` 入口链接、`default` 和 `profiles/<name>/`。
- **共享与私有边界**：对话、`history.jsonl`、`conversation_summaries.db`、`brain`、`skills`、`mcp` 等软链至 `~/.gemini/antigravity-cli/` 跨账号共享；Token、`settings.json`、`installation_id`、`cache/`、`daemon/`、`persistent_terminals/` 及原生 `log/` 按账号私有隔离。若共享项发生冲突（`DRIFT`），下次启动会询问确认后自动合并，被替换副本移入系统废纸篓。
- **全平台零侵入隔离**：直接通过 `exec` 加 `--app_data_dir` 与 `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` 启动原生 `agy`，在 macOS、Linux、桌面、SSH 以及 `agy acp` 下行为完全一致，完全不碰系统钥匙串，也不修改 `ZDOTDIR` / `BASH_ENV` 等 Shell 启动变量。

全程不修改任何 Shell 配置文件、`PATH` 或系统登录钥匙串。原生 `agy` 每次从 `PATH` 或 `~/.local/bin/agy` 动态查找（可用 `AGYX_REAL_AGY=/path/to/agy` 覆盖）。

## 安全性与合规边界

- **不做反代，不做自动轮换**：`agyx` 从不读取、提取或中转 OAuth Token，不修改任何网络请求或提示词，也不提供自动账号轮换；每次启动直接通过官方原生支持的 `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` 与 `--app_data_dir` `exec` 未修改的原版 `agy` 二进制。
- **本地凭据存储**：登录凭据以 `0600` 权限文件保存在 `0700` 的各账号目录内——与 `agy` 在 Linux 和 SSH 下的原生存储格式完全一致；在开启磁盘加密（如 macOS FileVault）的设备上，日常安全性与系统钥匙串相当（类似 `~/.ssh` 私钥）。使用者需注意：当前系统用户下的任何进程均可直接读取该文件，请勿同步 `~/.local/share/agyx` 或将其放入未加密备份，执行 `agyx uninstall` 后请清空废纸篓以彻底销毁旧凭据。

## 开发与测试

```sh
sh test/run.sh
sh test/release.sh
shellcheck -s sh -S warning bin/agy bin/agyx runtime/sync.sh test/run.sh test/release.sh scripts/release.sh scripts/install.sh
```

## 许可证

MIT，详见 [LICENSE](LICENSE)。
