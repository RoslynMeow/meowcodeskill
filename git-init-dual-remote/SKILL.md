---
name: git-init-dual-remote
description: 可选能力：初始化/重建本地 Git 仓库，并按需配置 Codeup + GitHub 双远端同步（普通开发仍只用单远端或不用本 Skill）。适用于从零 git init、按 STEP/阶段记录重建历史（空 Master 根提交 + dev 线性提交/标签 + Release merge）、把 GitHub 仓库创建为 Private、保持两个远端同一提交哈希以及推送分支/标签/发布节点。
---

# Git 仓库初始化与双远端同步（可选）

> 本 Skill **不是所有 Git 仓库的默认操作规范**。只有当用户明确要求以下任一项时才启用：
> - 初始化新的本地 Git 仓库（`git init` / 恢复历史）；
> - 给仓库增加/同步第二个远端（如 Codeup + GitHub）；
> - 按阶段文档（如 `STEP.md`）重建提交时间线；
> - 创建私有 GitHub 仓库并推送。
>
> 普通仓库/普通任务仍按仓库已有约定执行，不要擅自增加远端、改写历史、强推或改变分支模型。

## 1. 初始化前检查

```bash
git rev-parse --show-toplevel 2>/dev/null && echo "已有仓库"
ls -la .git 2>/dev/null
git status --short --branch
```

- 已有 `.git` 时不要重新 `git init` 覆盖；先确认用户意图与工作区状态。
- 先识别生成物/本地文件：`build/`、`dist/`、日志、`*.swp`、`.DS_Store`、`__pycache__/` 等不应提交。
- 优先写入仓库 `.gitignore`；仅本机临时忽略可写入 `.git/info/exclude`（不改动受版本控制的文件）。
- 仓库内嵌套的第三方仓库（含自己的 `.git`）不要误当普通文件提交；按用户选择保留为 submodule 或去掉嵌套 `.git` 后作为源码提交。

## 2. 初始化本地仓库（推荐形态）

```bash
git -c init.defaultBranch=Master init
git config user.name  "<常规作者>"
git config user.email "<常规作者邮箱>"
git config commit.gpgsign false
```

### 分支与首个提交

```text
*   Merge Release vX.Y.Z: dev -> Master   （发布时；no-ff，首父=空根提交，次父=dev tip）
|\
| * tag vX.Y.Z  ● feat: X.Y.Z <摘要>（阶段 N）
| *             ● feat: ...
|/
* chore: 初始化空的 Master 分支          （空树根提交）
```

```bash
# Master 上的空根提交
git commit --allow-empty -m "chore: 初始化空的 Master 分支"
git branch dev
git switch dev
```

- `Master` / `dev` 大小写按仓库约定；未约定时用 `Master`、`dev`。
- 普通新仓库也可以把首个实际代码提交直接放在 `dev`，发布前 `Master` 保持空根提交；是否保留空根提交按用户要求。
- 若只需普通单分支仓库，不强制创建 `dev` 或空根提交。

### 按 STEP/阶段重建历史（线性快照模式）

仅在用户要求“按 STEP 恢复历史/模拟提交时间线”时使用：

- 每个阶段/版本在 `dev` 上追加**一个**线性提交，**不要**为每个阶段创建 `feat/*` 分支或逐阶段 merge 提交。
- 提交消息：`feat: <版本> <摘要>（阶段 N）`；修复用 `fix:`；无独立版本号时可省略版本号。
- 在 `dev` 对应提交上打**轻量标签** `v<版本>`（`git tag vX.Y.Z`，不要 annotated tag 对象）。
- 文件按阶段归属提交（以最终文件内容近似历史）；无实际内容变化的阶段用 `--allow-empty` 保留时间线。
- 时间顺序：从首个阶段时间起，每个提交（含最终 Release merge）的 `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE` 比上一个晚 1 秒，统一时区（如 `+0800`）。
- 发布合并：在 `Master` 执行 `git merge --no-ff dev -m "Merge Release v<版本>: dev -> Master"`，保留 `dev`，合并后切回 `dev`。
- 合并后检查最终工作树与当前目录一致、`git status --porcelain` 为空、`git fsck --full --strict` 无错误。

## 3. 远端配置：单远端 / 双远端（按需）

**先确认用户要哪些远端；没有明确要求时不要自动添加第二个远端。**

### 单远端（默认）

```bash
git remote add origin <url>
git push -u origin Master dev
git push origin --tags
```

### Codeup + GitHub 双远端（仅用户明确要求时）

```bash
git remote add origin https://codeup.aliyun.com/<group>/<repo>.git
git remote add github https://github.com/<owner>/<repo>.git
git push -u origin Master dev
git push -u github Master dev
git push origin --tags
git push github --tags
```

- 约定：`origin` = Codeup，`github` = GitHub；如仓库已有命名，沿用已有命名。
- 注意 `git push -u github Master dev` 会把两个本地分支的 upstream 都改成 `github/*`；如需保留 `dev` 跟踪 `origin/dev`，推送后修正：
  ```bash
  git branch --set-upstream-to=origin/dev dev
  ```
- 两个远端必须保持**同一提交哈希**才叫同步。

## 4. 双远端提交 / 合并 / PR 规则

| 操作 | 做法 |
|---|---|
| 日常提交到 `dev` | 本地 commit 后分别 `git push origin dev` 与 `git push github dev` |
| 版本节点 | 在 `dev` 提交上打轻量标签 `vX.Y.Z`，分别推送标签到两个远端 |
| 合并到 `Master` | 本地 `git switch Master && git merge --no-ff dev`，把**同一个合并提交**分别推到 `origin Master` 与 `github Master` |
| 平台 PR | Codeup 与 GitHub 是独立平台；如需 PR 记录可在两边各建 PR，但**只合并一次**（本地 no-ff 合并或只在一个平台合并），再把同一提交同步到另一边 |
| 禁止 | 不要在两个平台分别点 Merge 生成两个不同合并提交；不要用 `ff-only` / squash / rebase 合并 PR（除非用户明确要求） |

### 发布合并消息

```text
Merge Release v<版本>: dev -> Master
```

- 合并提交作者可使用仓库常规作者；若 GitHub 私有邮箱保护拒绝，必须改用 GitHub noreply 邮箱（见 §5）。
- 合并后两边 `Master`、`dev`、标签指向应一致；用下面命令核对：

```bash
git ls-remote --heads --tags origin
git ls-remote --heads --tags github
git status --short --branch
```

## 5. 创建 Private GitHub 仓库与邮箱保护

### 创建私有仓库（不暴露令牌）

优先用 `gh`（如已安装且已登录）：

```bash
gh repo create <owner>/<repo> --private --source . --remote github --push
```

没有 `gh` 时，可从环境变量或 `git credential fill` 读取令牌，调用 GitHub API；**不要把令牌写进仓库、命令行输出或回复**：

```bash
tok=$(printf 'protocol=https\nhost=github.com\n\n' | git credential fill | sed -n 's/^password=//p')
# 创建私有仓库
curl -sS -X POST -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' \
  https://api.github.com/user/repos \
  -d '{"name":"<repo>","private":true,"auto_init":false}'
# 设置默认分支（若需要）
curl -sS -X PATCH -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' \
  https://api.github.com/repos/<owner>/<repo> -d '{"default_branch":"Master"}'
# 校验必须为 private，且匿名访问返回 404
curl -sS -H "Authorization: Bearer $tok" https://api.github.com/repos/<owner>/<repo> | grep '"private": true'
curl -sS -o /dev/null -w '%{http_code}\n' https://api.github.com/repos/<owner>/<repo>
```

- **推送前必须确认 `private: true`**；匿名访问 API/页面应为 `404`。
- 不要创建 public 仓库后“稍后改 private”；创建时就指定 private。
- 本机若 GitHub 直连不稳定，推送/API 可走用户已有代理（如 `https_proxy=http://127.0.0.1:1080`）；不要把代理凭据写入仓库。

### 邮箱隐私（GH007）

- GitHub 开启私有邮箱保护时，推送含个人邮箱的提交会报：
  `GH007: Your push would publish a private email address`
- 初始化/提交前统一使用 GitHub noreply 邮箱，例如：
  `<github-user-id>+<login>@users.noreply.github.com`（可从 `/user` 的 `id`、`login` 获取）。
- 若已有提交被拒：**只改写被拒的提交**（如仅最终 Release merge），保留树、父提交、消息和时间不变；不要擅自改写整个仓库历史。
- 改写远端已有提交会造成哈希变化；同步到另一远端前必须获得用户明确确认，再使用精确的 `--force-with-lease=<branch>:<old-hash>`，禁止裸 `--force`。

## 6. 版本节点（发布）

- 按项目版本规则递增版本号（通常 `CMakeLists.txt` 的 `project(... VERSION ...)` 为唯一来源），同步打包脚本回退值、文档示例与当前版本说明。
- 在 `dev` 提交上打轻量标签 `v<新版本>`；推送标签到所有已配置远端。
- 在 `Master` 上 `--no-ff` 合并 `dev`，消息 `Merge Release v<新版本>: dev -> Master`，把同一合并提交推到所有远端。
- 如只是文档修改也需按项目规则决定是否递增修改号；不要擅自跳版本。

## 7. 安全约束

- 未经用户明确指示，不 `git init` 覆盖已有仓库、不添加远端、不推送、不合并、不创建/修改 GitHub 仓库可见性。
- 禁止对 `Master`/`dev` 裸 `--force`、rebase、reset；确需同步已改写历史时只用精确 `--force-with-lease` 并先获得确认。
- 不把令牌、密码、代理凭据写入仓库或回复；读取凭据后不回显。
- 不提交 `build/`、`dist/` 等生成物（除非用户明确要求）；不把嵌套 `.git` 误提交。
- 双远端操作完成后报告：两边分支/标签哈希是否一致、工作区是否干净、是否发生历史改写及原因。
