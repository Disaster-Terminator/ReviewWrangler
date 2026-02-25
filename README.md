# ReviewWrangler

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**PR Review Thread 管理工具** - 获取、解析、解决 GitHub PR 审查评论线程

核心功能：

- **Thread 操作**：获取 Thread ID、resolve、reply
- **AI 评论解析**：Sourcery / Qodo / Copilot 结构化解析
- **本地状态追踪**：TinyDB 持久化，支持批量处理

## 安装

```bash
pip install review-wrangler
```

## 认证

需要具备 `repo` 权限的 GitHub Personal Access Token：

```bash
# 环境变量
export GITHUB_TOKEN="ghp_your_token"

# 或在当前目录创建 .env 文件
echo "GITHUB_TOKEN=ghp_your_token" > .env
```

## CLI 命令

### 获取评论线程

```bash
rw fetch --owner <OWNER> --repo <REPO> --pr <PR_NUMBER>
```

### 列出线程

```bash
# 列出所有线程
rw list

# 按状态过滤
rw list --status pending
rw list --status resolved
rw list --status ignored

# 按来源过滤
rw list --source Sourcery
rw list --source Qodo
rw list --source Copilot

# 指定输出格式
rw list --format table  # 默认，需要安装 rich
rw list --format json
```

### 解决线程

```bash
rw resolve \
  --owner <OWNER> --repo <REPO> \
  --thread-id <THREAD_ID> \
  --type <TYPE> \
  --reply "回复内容"
```

解决类型：

| 类型 | 含义 | 本地状态 |
|------|------|----------|
| `code_fixed` | 已修复代码 | `resolved` |
| `adopted` | 采纳建议（无需改代码） | `resolved` |
| `rejected` | 拒绝建议 | `ignored` |
| `false_positive` | 误报 | `ignored` |
| `outdated` | 已过时 | `ignored` |

示例：

```bash
# 接受建议并修复
rw resolve --owner octocat --repo hello-world --thread-id xxx --type code_fixed --reply "已修复"

# 拒绝建议
rw resolve --owner octocat --repo hello-world --thread-id xxx --type rejected --reply "不需要修改"
```

### 列出总览意见

```bash
rw overviews
rw overviews --format json
```

### 确认总览意见

```bash
# 确认所有
rw acknowledge --all

# 确认单个
rw acknowledge --id <OVERVIEW_ID>
```

### 显示统计信息

```bash
rw stats
rw stats --format json
```

### 申请 AI 审查

```bash
rw request-review --owner <OWNER> --repo <REPO> --pr <PR_NUMBER> --sourcery
rw request-review --owner <OWNER> --repo <REPO> --pr <PR_NUMBER> --qodo
rw request-review --owner <OWNER> --repo <REPO> --pr <PR_NUMBER> --all
```

## 本地状态说明

每个线程有三种本地状态：

| 状态 | 含义 | 云端状态 |
|------|------|----------|
| `pending` | 待处理 | 未 resolve |
| `resolved` | 已接受（已修复/采纳） | 已 resolve |
| `ignored` | 已拒绝（误报/过时/拒绝） | 已 resolve |

**状态同步策略**：

- 云端 `resolve` 后，本地 `pending` 会自动同步为 `resolved`（标记为 `manual_on_github`）
- 本地 `resolved` / `ignored` 状态在 `fetch` 后会保留，不会被覆盖

## Python API

```python
from review_wrangler.resolver import ReviewResolver

resolver = ReviewResolver(token="ghp_xxx", owner="octocat", repo="hello-world")
resolver.fetch_threads(pr_number=123)

# 获取待处理线程
pending = resolver.get_pending_threads()

# 解决线程
resolver.resolve_thread(thread_id="xxx", resolution_type="code_fixed", reply_text="已修复")

# 列出线程（支持过滤）
threads = resolver.list_threads(status="pending", source="Sourcery")

# 获取统计信息
stats = resolver.get_statistics()
```

## 数据存储

数据存储在当前工作目录的 `data/` 文件夹：

```
./data/
├── review_threads.json    # TinyDB 数据库
└── review_threads.lock    # 并发锁
```

> **设计说明**：每个工作目录管理一个 PR 的数据。适合 git worktree 或单项目工作流。

## 支持的 AI 审查工具

| 工具 | Bot 用户名 | 解析能力 |
|------|-----------|---------|
| Sourcery | `sourcery-ai[bot]` | 结构化摘要、Prompt for AI Agents |
| Qodo | `qodo-ai[bot]` / `codium-ai[bot]` | 逐行 Thread、类型标记 |
| Copilot | `copilot-pull-request-reviewer` | 纯文本评论 |

## 本地开发

```bash
git clone https://github.com/your-org/review-wrangler.git
cd review-wrangler
pip install -e ".[dev]"
pytest
```

## License

[MIT License](LICENSE)
