---
name: codeup-pr-workflow
description: 阿里云 Codeup 的 Git 分支与 PR 工作流。用于 Master 存正式版本、dev 日常开发、feat/* 从 dev 分出并 PR 合并回 dev、测试完成后 dev 经 PR 正常 merge 到 Master 的场景；也包含按 STEP/版本阶段重建历史时的线性快照模式（空 Master 根提交、dev 线性 feat 提交+标签、最终一次 Release merge）。包含 PR 状态说明、合并报告评论、普通 merge（禁止 ff-only）以及未经用户明确指示不得合并/强推的约束。
---

# Codeup PR 工作流

## 核心分支模型

```text
Master   只保存正式版本，不直接堆日常提交
  ↑       dev → Master：只在发布/开发测试完成后，经 PR 用普通 merge 合并
dev      日常集成分支，功能开发都汇合到这里
  ↑       feat/* → dev：功能完成后经 PR 用普通 merge 合并
feat/*   从最新 dev 分出的功能分支，一个分支对应一个任务
```

- `Master` 和 `dev` 名称大小写固定，不要写成 `master`/`Dev`。
- `feat/<简短描述>` 必须从最新的 `origin/dev` 创建。
- `Master` 只通过 `dev → Master` 的 PR 更新；不要在 `Master` 上直接开发。
- 初始空 `Master`（如果存在）是时间线的一部分，不能丢弃。
- 合并提交永远使用 **普通 merge（`no-fast-forward`）**，保留合并记录；不要用 `ff-only`，不要 squash/rebase 后合并，除非用户明确要求。
- 区分两种场景：日常功能开发用 `feat/* → dev` PR（上面模型）；按阶段/版本重建或整理历史（如依据 `STEP.md` 离线回放）用下面的**线性快照模式**，不要为每个阶段建 `feat/*` 分支，也不要给 `dev` 制造逐阶段 merge 提交。

## 历史重建/版本快照模式（与 DPCR 仓库一致）

适用于本地无远端 PR、按阶段记录重建仓库时间线的场景。目标形态是：**dev 线性一条链，每个阶段/版本一个提交并打标签；Master 只有初始空根提交 + 最后（或发布时）一次 `dev → Master` 的 Release merge**。

```text
Master  Merge Release vX.Y.Z: dev -> Master   (no-ff，首父=初始空根提交，次父=dev tip)
  ↑
  |      tag vX.Y.Z  ────────────● feat: X.Y.Z <摘要>（阶段 N）
  |                              ● feat: X.Y.(Z-1) ...
dev  ────────────────────────────● ...
  ↑
  ● chore: 初始化空的 Master 分支（空树根提交）
```

规则：

- 根提交放在 `Master`：空树、`chore: 初始化空的 Master 分支`（作者用仓库常规作者，如 `RoslynMeow`）；`dev` 从该根提交切出。
- 每个阶段/版本直接在 `dev` 上追加**一个**提交，不建 `feat/*` 分支、不产生 merge 提交；消息格式：
  - 功能：`feat: <版本号> <阶段摘要>（阶段 <N>）`
  - 修复：`fix: <版本号> <摘要>（阶段 <N>）`
  - 多个阶段共用一个版本段/无独立版本号时可省略版本号，只保留摘要和阶段号。
- 在 `dev` 的对应提交上打**轻量标签** `v<版本号>`（如 `v0.1.1.52`），不要打空标签或额外创建 annotated tag 对象。
- 发布完成时，切到 `Master` 用普通 merge（`--no-ff`）合并 `dev`：
  - 合并消息：`Merge Release v<版本号>: dev -> Master`
  - `Master` 保留初始空根提交作为第一父提交，不提前推进；合并后 `Master` 与 `dev` 树一致。
  - 合并提交作者可为主合并人（如 `<合并人姓名> <noreply@users.noreply.github.com>`），开发者提交仍为常规作者。
  - 保留 `dev` 分支，合并后切回 `dev`。
- 若需要模拟时间顺序：从首个阶段时间起，每个提交（包括最终 Release merge）`GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE` 比上一个晚 1 秒，保证 `git log --date-order` 与阶段顺序一致。
- 文件内容按阶段归属提交到对应 dev 提交；无实际内容变化的阶段可用 `--allow-empty` 保留时间线。最终工作树必须与当前目录一致。

## 工作流程

### 1. 开始功能开发

```bash
git fetch origin
git switch dev
git pull --ff-only origin dev
git switch -c feat/<name> origin/dev
```

开发、提交并推送：

```bash
git add ...
git commit -m "feat: <说明>"
git push -u origin feat/<name>
```

### 2. feat/* → dev

1. 确认工作区干净、已推送、测试通过（按项目实际情况构建/测试）。
2. 创建 PR：`source=feat/<name>`，`target=dev`。
3. PR 标题和描述写明**当前状态**：

```markdown
## 当前状态
- 实现内容：...
- 涉及模块/文件：...
- 验证结果：...
- 已知风险/待办：...
```

4. 向用户报告 PR 链接和当前状态。
5. **只有用户明确指示合并后才合并**。合并前先给 PR 发表合并报告评论，再执行普通 merge。
6. 合并后同步 `dev`，并**删除已合并的 feat 分支（本地 + 远端）**，仓库里只保留正在开发中的 `feat/*` 分支：

```bash
git fetch origin
git switch dev
git merge --ff-only origin/dev
git branch -d feat/<name>            # 已合并时才可 -d
git push origin --delete feat/<name>
```

说明：删除已合并的 feat 分支不会丢失任何提交（合并提交已把其提交纳入 `dev` 历史），PR 记录和评论仍保留，代码搜索/索引继续基于 `dev`/`Master`。不要删除仍在开发、尚未合并的 feat 分支，也不要删除 `dev`/`Master`。

### 3. dev → Master（发布/测试完成）

1. 确认 `dev` 上开发与测试完成，工作区干净，已推送到 `origin/dev`。
2. 创建 PR：`source=dev`，`target=Master`。
3. PR 描述写当前版本状态和发布摘要（范围、版本、验证结果、风险）。
4. 向用户报告 PR 链接和状态；**得到用户明确合并指示后**再合并。
5. 合并前发表合并报告评论，然后使用 **no-fast-forward** 普通 merge，保留 `dev` 分支。
6. 合并后同步本地 `Master`，更新远端引用，并切回 `dev`：

```bash
git fetch origin
git switch Master
git merge --ff-only origin/Master
git switch dev
```

## 合并报告规则

阿里云 Codeup 技术上不强制写报告，但本项目流程要求：**每次合并 PR 前，先在 PR 里发一条整体报告评论**，再调用合并接口。

评论模板：

```markdown
## 合并报告：<标题>

**合并范围**：<分支/提交范围，例如 dev 自上次发布以来的提交>
**合并方式**：`no-fast-forward`，普通 merge，保留合并提交
**变更统计**：<文件数、增删行数，可用 git diff --stat 获取>
**验证结果**：<构建/测试/手工验证>
**风险与未完成项**：<...>

**分支**：`<source>` → `<target>`
**合并后状态**：<目标分支指向的合并提交。feat→dev：源 feat 分支已删除（本地+远端），只保留开发中的 feat 分支；dev→Master：保留 dev 分支>
```

- 报告内容必须来自实际检查结果，不要编造测试通过。
- PR 描述和评论是交付记录的一部分；创建 PR 时就写清楚状态，不要留空。

## 安全约束

- **未经用户明确指示，不得合并任何 PR**；创建 PR 后等待用户决定。
- 不得对 `Master` 或 `dev` 执行 `git push --force` / `--force-with-lease` / rebase / reset 等改写历史的操作，除非用户明确要求。
- 禁止用 `ff-only` 或 squash 合并 PR 来“图省事”；必须用 `no-fast-forward` 保留合并提交和时间线。
- 已合并进 `dev` 的 `feat/*` 分支在合并完成后及时删除（本地 `git branch -d` + 远端 `git push origin --delete`）；仓库只保留仍在开发中的 feat 分支。`dev` 和 `Master` 永远保留。
- 不要把令牌、密码写进仓库或命令输出；读取凭据后不要在回复里回显。
- 合并前确认源分支/目标分支正确、工作区干净、无未提交改动；避免把 `build/` 等生成物提交进去。
- 操作完成后向用户报告：PR 链接、PR 状态、合并提交哈希、本地/远端分支状态。

## 云效 Codeup OpenAPI 速查

凭据（不要回显）：

- 令牌：`CODEUP_TOKEN` 环境变量，或 `~/.config/codeup/token`
- 组织 ID：`CODEUP_ORG_ID` 环境变量，或 `~/.config/codeup/org_id`
- 中心版域名：`https://openapi-rdc.aliyuncs.com`
- 请求头：`x-yunxiao-token: <token>`
- 仓库可从 `git remote get-url origin` 解析 `codeup.aliyun.com/<group>/<repo>.git`，再 URL 编码成 `<group>%2F<repo>` 查仓库 ID

接口：

| 操作 | 方法与路径 |
|---|---|
| 查仓库（获取数字 id） | `GET /oapi/v1/codeup/organizations/{orgId}/repositories/{urlencodedPath}` |
| 创建合并请求 | `POST /oapi/v1/codeup/organizations/{orgId}/repositories/{repoId}/changeRequests` |
| 查询合并请求 | `GET /oapi/v1/codeup/organizations/{orgId}/repositories/{repoId}/changeRequests/{localId}` |
| 发报告评论 | `POST /oapi/v1/codeup/organizations/{orgId}/repositories/{repoId}/changeRequests/{localId}/comments` |
| 合并 | `POST /oapi/v1/codeup/organizations/{orgId}/repositories/{repoId}/changeRequests/{localId}/merge` |

创建 PR body 关键字段：

```json
{
  "sourceProjectId": 123,
  "targetProjectId": 123,
  "sourceBranch": "feat/xxx",
  "targetBranch": "dev",
  "title": "标题",
  "description": "当前状态/说明"
}
```

合并 body 关键字段：

```json
{
  "mergeType": "no-fast-forward",
  "mergeMessage": "Merge ...",
  "removeSourceBranch": false
}
```

评论 body 关键字段：

```json
{
  "comment_type": "GLOBAL_COMMENT",
  "content": "报告内容",
  "draft": false,
  "resolved": false
}
```

辅助脚本（与 `SKILL.md` 同目录的 `scripts/codeup_pr.py`）可直接执行上述操作：

```bash
python3 scripts/codeup_pr.py list
python3 scripts/codeup_pr.py show --id 1
python3 scripts/codeup_pr.py create --source dev --target Master --title "Release vX.Y.Z" --description-file pr.md
python3 scripts/codeup_pr.py comment --id 1 --content-file report.md
python3 scripts/codeup_pr.py merge --id 1 --message "Merge release vX.Y.Z: dev -> Master"
```

脚本默认读取上述令牌/组织 ID 文件、从当前 git 仓库的 origin 解析仓库路径，并且合并固定使用 `no-fast-forward`、默认保留源分支。
