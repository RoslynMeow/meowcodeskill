# meowcodeskill

可复用的 [OpenCode](https://opencode.ai/) Skills 集合。每个子目录是一个独立 Skill（包含 `SKILL.md`，可附带 `scripts/`、`references/` 等），通过 Git 同步和分发。

## 包含的 Skills

| Skill | 说明 |
|---|---|
| [`codeup-pr-workflow`](codeup-pr-workflow/SKILL.md) | 阿里云 Codeup 的分支与 PR 工作流：`Master` 存正式版本、`dev` 日常集成、`feat/*` PR 合并、合并报告、普通 merge（禁止 ff-only），以及按 `STEP.md` 阶段重建历史的线性快照模式；附带 `scripts/codeup_pr.py` 操作 Codeup OpenAPI |
| [`git-init-dual-remote`](git-init-dual-remote/SKILL.md) | **可选**能力：初始化/重建 Git 仓库（空 `Master` 根提交、`dev` 线性提交与轻量标签、Release merge），按需配置 Codeup + GitHub 双远端同步、创建 Private GitHub 仓库、处理邮箱隐私与版本节点 |
| [`project-docs-workflow`](project-docs-workflow/SKILL.md) | 新任务开始时询问用户是否启用项目文档记录（`README.md` / `STEP.md` / `INSTRUCT.md` / `DESIGN.md`），按任务/PR 增量维护文档，并要求关键代码注释默认中英双语 |

> `git-init-dual-remote` 不是所有 Git 仓库的默认操作；只有用户明确要求初始化仓库、重建历史或配置双远端同步时才使用。

## 安装到 OpenCode

### 方式 A：独立目录 + 配置 `skills`（推荐，便于 `git pull` 同步）

```bash
git clone https://github.com/RoslynMeow/meowcodeskill.git ~/meowcodeskill
```

在 `~/.config/opencode/opencode.json`（或 `opencode.jsonc`）中加入：

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": [
    "~/meowcodeskill"
  ]
}
```

保存后 OpenCode 会自动重新加载 Skills；也可执行 `/reload`。

### 方式 B：直接放进全局 skills 目录

OpenCode 支持在 `~/.config/opencode/skills/` 下用分组目录组织 Skill，因此可以直接克隆为子目录：

```bash
git clone https://github.com/RoslynMeow/meowcodeskill.git ~/.config/opencode/skills/meowcodeskill
```

目录形如 `~/.config/opencode/skills/meowcodeskill/<skill-id>/SKILL.md`，会被自动发现。

## 同步更新

```bash
cd ~/meowcodeskill   # 或 ~/.config/opencode/skills/meowcodeskill
git pull --ff-only
```

## 添加新 Skill

1. 在仓库根目录新建 `<skill-id>/` 目录；
2. 添加 `<skill-id>/SKILL.md`，顶部包含 YAML frontmatter：

   ```markdown
   ---
   name: <skill-id>
   description: 说明这个 Skill 何时使用、能做什么
   ---

   # 标题

   具体步骤与约束……
   ```

3. 需要脚本/参考文档时放在同一目录下的 `scripts/`、`references/` 等子目录中，并在 `SKILL.md` 里用相对路径引用；
4. 更新本 `README.md` 的 Skills 表格；
5. 提交并推送后，其他人执行 `git pull --ff-only` 即可同步。

## 注意

- 不要把令牌、密码、个人私密邮箱等敏感信息写进 Skill；凭据请通过环境变量或用户本机文件读取。
- 本仓库默认公开；若需要私有，请在 GitHub 仓库设置中调整可见性。
