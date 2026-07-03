# server-monitor 升级指南

本文档汇总了 server-monitor 项目在部署后的几种脚本升级方式，适用于不同的运维场景。

## 前置说明

`scripts/update.sh` 的原理是从仓库根目录读取源文件，覆盖 `--prefix` 指定的安装路径下的可执行脚本（shell 和 python 文件），同时**绝不触碰** `config.sh`、`data/`、`logs/`、`keys/` 和 cron 配置。

因此 update.sh 本身要求仓库代码在服务器上存在（即需要 git clone 或 rsync 过来）。如果生产环境不方便保留完整仓库，可采用下方的替代方案。

## 方案对比

| 方案 | 需要 git | 需要仓库 | 适合场景 | 批量部署 |
|------|----------|----------|----------|----------|
| update.sh 升级 | 需要 | 需要 | 开发/测试环境，master 节点 | 不适合 |
| 手动 SCP 单文件 | 不需要 | 不需要 | 偶尔改一两个脚本 | 手动逐个 |
| rsync 同步目录 | 不需要 | 仅 master 需要 | 生产环境，多 agent 节点 | 天然支持 |
| 批量推送脚本 | 不需要 | 仅控制端需要 | 大规模集群，标准化运维 | 天然支持 |

## 方案一：update.sh 升级

在已 clone 仓库的服务器上使用。

### 步骤

1. 拉取最新代码：

   ```bash
   cd /path/to/server-monitor
   git pull
   ```

2. 执行升级：

   ```bash
   # 同时升级 agent 和 master
   bash scripts/update.sh --all --prefix /share/server-monitor

   # 只升级 agent
   bash scripts/update.sh --agent --prefix /share/server-monitor

   # 只升级 master
   bash scripts/update.sh --master --prefix /share/server-monitor
   ```

3. 上线前 dry-run 确认变更范围：

   ```bash
   bash scripts/update.sh --all --prefix /share/server-monitor --dry-run
   ```

### 安全性保证

- 只覆盖 `.sh`、`.py` 和 `config.example.sh`
- 不会修改 `config.sh`、`data/`、`logs/`、`keys/`
- 不会调整 cron 配置

---

## 方案二：手动 SCP 单文件

无需 git，从任意一台持有最新代码的机器直接推送单个文件。

### 步骤

```bash
# 推送 agent 采集脚本
scp agent/collect_local.sh \
    user@agent-node:/share/server-monitor/agent/collect_local.sh

# 推送 S.M.A.R.T. 采集模块
scp agent/collectors/disk_smart.py \
    user@agent-node:/share/server-monitor/agent/collectors/disk_smart.py

# 推送 master 上传模块
scp master/agent_upload.py \
    user@master-node:/share/server-monitor/master/agent_upload.py
```

### 适用场景

- 只改了 1-2 个文件，不想推到所有节点
- agent 上没有安装 git

---

## 方案三：rsync 同步目录

在 master 或管理机上保留一份最新仓库，通过 rsync 将 agent 目录整体同步到所有 agent 节点，排除 config.sh 避免覆盖配置。

### 步骤

```bash
rsync -avz --exclude='config.sh' \
    /path/to/repo/agent/ \
    user@agent-node:/share/server-monitor/agent/
```

### 特点

- 一次同步所有 agent 脚本，速度比逐个 SCP 快
- `--exclude='config.sh'` 保证不会冲掉目标服务器上的配置
- 支持 rsync 的增量传输，仅传输变更部分

---

## 方案四：批量推送脚本

将 rsync 方案封装为一键推送脚本，适合管理大量 agent 节点。

### 脚本示例

```bash
#!/bin/bash
# push_agent_update.sh — 批量推送 agent 更新到所有 agent 节点

set -euo pipefail

REPO_AGENT="/path/to/server-monitor/agent"
PREFIX="/share/server-monitor"

NODES=(
    "user1@192.168.2.101"
    "user1@192.168.2.102"
    "user2@192.168.3.101"
)

for node in "${NODES[@]}"; do
    echo "Syncing agent to ${node} ..."
    rsync -avz --exclude='config.sh' \
        "${REPO_AGENT}/" "${node}:${PREFIX}/agent/"
    echo "Done: ${node}"
done

echo "All nodes updated."
```

同样方式也可写一个 `push_master_update.sh` 用于 master 节点更新。

---

## 补充：仅推送配置变更

配置模板 `config.example.sh` 更新后，如果希望 agent 节点同步到最新模板，但又不希望覆盖 `config.sh`，可用 rsync 的 include/exclude 精确匹配：

```bash
rsync -avz --include='config.example.sh' --include='*/' --exclude='*' \
    /path/to/repo/agent/ \
    user@agent-node:/share/server-monitor/agent/
```

这样只会同步 `config.example.sh`，完全不影响其他文件。
