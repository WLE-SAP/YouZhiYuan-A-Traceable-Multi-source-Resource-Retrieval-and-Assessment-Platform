# 邮知源 · 开发与测试前后操作手册

> 适用于当前 Windows 11 + VS Code + Docker Desktop 环境，也兼容在 WSL/Linux 中按同样的命令顺序操作。
>
> 项目根目录：`C:\Users\Administrator\Documents\docs\邮知源`
>
> GitHub：<https://github.com/WLE-SAP/YouZhiYuan-A-Traceable-Multi-source-Resource-Retrieval-and-Assessment-Platform>
>
> 版本号与更新内容分别见根目录 `VERSION` 和 `CHANGELOG.md`；每次发布前先写版本说明，再发布。

## 0. 一页速查

| 时机 | 必须做的事 |
|---|---|
| 开发前 | 打开 VS Code → `git pull --rebase` → 看 `git status` → 需要时手动启动 Docker Desktop → 启动要用的服务 |
| 开发中 | 用分支开发 → 小步提交 → 改模型才做 Alembic 迁移 → 改依赖同步锁文件 |
| 测试前 | 确认测试环境 → 更新数据库 → 跑后端 pytest → 跑前端 typecheck / build → 做接口/页面冒烟 |
| 测试后 | 停开发服务器 → `docker compose stop` → 查端口和日志 → 记录测试结果 → 清理临时文件 |
| 收工前 | 再跑一次关键测试 → `git status` 检查变更 → 更新 CHANGELOG → 提交 → 推送 |
| 发布时 | 更新 `VERSION`、应用版本号、`CHANGELOG.md`、版本说明 → 提交 → 打 tag → 推送 → GitHub Release |

**Docker Desktop 不设开机启动，Compose 里也没有 `restart` 策略。** 每次需要 Docker 时手动打开 Docker Desktop；收工后按本节建议停止容器。不要修改这两个约定，否则会出现“没打算启动却占用了端口”的情况。

## 1. 固定约定

### 1.1 目录和端口

```powershell
$project = 'C:\Users\Administrator\Documents\docs\邮知源'
Set-Location $project
```

| 服务 | 端口 | 默认本地开发 | Docker 全栈 |
|---|---:|---|---|
| 前端 Next.js | 3000 | `pnpm dev` | `frontend` 容器 |
| 后端 FastAPI | 8000 | `.venv` + `uvicorn` | `backend` 容器 |
| PostgreSQL | 5432 | 不启动 | `db` 容器 |
| Redis | 6379 | 不启动（自动回退内存缓存） | `redis` 容器 |

### 1.2 两种运行模式，二选一

**模式 A：本地开发（最常用，不需要 Docker）**

- 后端默认 SQLite：`backend/youzhiyuan.db`；
- 前端默认通过 Next.js 的 `/api` 代理访问 `127.0.0.1:8000`；
- 适合改代码、跑 pytest、做前端页面。

**模式 B：Docker 全栈（联调/验收/演示部署时用）**

- 需要手动启动 Docker Desktop，并等它显示 **Engine running**；
- 在 `deploy/` 下执行 `docker compose up -d --build`；
- 容器使用 PostgreSQL + Redis，前后端也由容器提供。

> 不要同时开模式 A 的后端/前端和模式 B 的 `backend`/`frontend` 容器，它们会抢 8000/3000 端口。
> 如果只想用 Docker 提供数据库和缓存，执行 `docker compose up -d db redis`，并自行设置后端环境变量指向本地端口。

### 1.3 分支和提交

- `main` 只放可运行、测试通过的版本；
- 功能开发从 `main` 切分支：`feat/xxx`；修复用 `fix/xxx`；文档用 `docs/xxx`；
- 提交信息用“类型: 做了什么”，例如：
  - `feat(search): 增加课程复习场景`
  - `fix(dedup): 修复短标题误合并`
  - `docs(release): 补充 v0.8.0 版本说明`
- 不要把 `.venv/`、`node_modules/`、`.next/`、`deploy/data/`、`deploy/.env`、`*.db`、API key 提交进仓库；
- 推送前先看 `git status` 和 `git diff --stat`，确认没有把测试数据、截图或个人信息误提交。

### 1.4 版本号

- 使用 SemVer：`MAJOR.MINOR.PATCH`；
- 当前版本从仓库上一版 `0.7` 延续，当前发布为 `0.8.0`；
- 版本号同时存在于：`VERSION`、`backend/app/__init__.py`、`backend/app/config.py`、`frontend/package.json`；发布时必须一起改；
- 每次发布把变更写入 `CHANGELOG.md`，并在 `docs/releases/vX.Y.Z.md` 写一份可直接粘贴到 GitHub Release 的版本说明。

## 2. 每次开发前（约 2–3 分钟）

### 2.1 同步代码、打开工作区

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源'
git status
git pull --rebase
code .
```

- 如果 `git status` 有未提交改动，先确认它们是自己的改动，再决定提交或暂存（`git stash`）。
- VS Code 打开后，右下角/状态栏确认 Python 解释器是：
  `backend\.venv\Scripts\python.exe`。
- 推荐扩展和任务配置在 `.vscode/`，不要移除 `.vscode/settings.json`。

### 2.2 需要 Docker 时：手动启动

1. 从开始菜单/桌面快捷方式手动打开 **Docker Desktop**（它不是开机自启）；
2. 等待显示 **Engine running**。

只启动数据库和缓存（本地后端 + Docker 基础设施）：

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\deploy'
docker compose up -d db redis
docker compose ps
```

全栈模式：

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\deploy'
docker compose up -d --build
docker compose ps
```

**做完看到**：各服务为 `Up` 或 `healthy`。端口，以及 `deploy/data/pg` 中的数据库数据会保留。

> 首次在 Windows 上启动 Docker 前，确认 WSL 2 已安装并已重启过电脑；如果提示虚拟化未启用，先完成 Windows 重启，而不是反复重启容器。

### 2.3 模式 A：启动本地后端

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\backend'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

新终端验证：

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/health'
```

首次启动且数据库为空时会自动导入演示快照。不要提交生成的 `youzhiyuan.db`。

### 2.4 模式 A：启动本地前端

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\frontend'
pnpm dev
```

打开 <http://127.0.0.1:3000>。如果 8000 端口后端未启动，页面会提示无法连接后端。

### 2.5 VS Code 方式（推荐）

`Ctrl+Shift+P` → **Tasks: Run Task**：

- `Backend: dev (uvicorn)` / `Frontend: dev (Next.js)`
- `Backend: tests (pytest)` / `Frontend: typecheck` / `Frontend: build`
- `Docker: up (full stack)` / `Docker: down` / `Docker: logs (follow)`

调试：F5 选择 `Backend: FastAPI (uvicorn --reload)`、`Backend: pytest (debug)` 或
`Full stack: backend + frontend (Edge)`。

## 3. 开发过程中的约定

1. **先开分支再改代码**：`git switch -c feat/your-topic`。
2. **改模型才做迁移**：

   ```powershell
   Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\backend'
   .\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "描述这次结构变化"
   .\.venv\Scripts\python.exe -m alembic upgrade head
   ```

   只改前端文案或文档时不要生成空迁移。
3. **改依赖时同步文件**：
   - 后端：修改 `backend/requirements.txt`，然后重建或更新 `.venv`；
   - 前端：`pnpm add ...` 后提交 `package.json` 和 `pnpm-lock.yaml`。
4. **不要改数据源边界**：新增源必须写进 `docs/sources/`、`backend/app/source_meta.py`、`.vscode` 推荐清单或 README；
   只抓公开元数据和摘要，不抓登录/付费内容、不转存全文。
5. **测试先写到测试文件**：新的去重规则、评分规则或 API 行为必须能在 `backend/tests/` 里复现。
6. **敏感信息只进 `.env`**：不要把管理员令牌、API key、邮箱、个人联系方式写进代码并提交。

## 4. 每次测试前

### 4.1 先确定测试环境

在测试记录里写清楚：日期、提交号（`git rev-parse --short HEAD`）、版本号、模式 A/B、Docker Desktop 是否已启动。

### 4.2 数据和服务准备

**本地模式 A**（SQLite，不需要 Docker）：

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\backend'
.\.venv\Scripts\python.exe -m app.cli seed
```

- 如果改过模型：先执行 `alembic upgrade head`；
- 如果要测试实时采集：按需设置 `OPENALEX_API_KEY` 等环境变量，先小批量运行；
- 确认没有旧进程占用 3000/8000。

**Docker 模式 B**：

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\deploy'
docker compose ps
docker compose logs --tail=100 backend
```

- 改了 Dockerfile、依赖或 compose：使用 `up -d --build` 重建，不要只 `restart`；
- 确认 `db`、`redis` 为 healthy 后再测前后端；
- 不要在测试前随手 `docker compose down -v`，它会删除 `deploy/data/pg`。

### 4.3 必跑测试

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\backend'
.\.venv\Scripts\python.exe -m pytest -q
```

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\frontend'
pnpm typecheck
pnpm build
```

预期：

- 后端 34 项测试通过；
- 前端类型检查和生产构建无错误。

### 4.4 接口和页面冒烟

- 打开 VS Code 中的 `api-examples.http`，依次点：
  `health` → 英文检索 → 中文检索 → 场景 → 详情/引用 → `events` → 管理接口（非必要时不调用实时采集）。
- 或使用 PowerShell：

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/search?q=information%20retrieval&limit=3'
Invoke-RestMethod 'http://127.0.0.1:8000/api/search?scene=course_review&limit=3'
```

- 前端至少检查：检索页 `/`、数据源页 `/sources`、方法与边界页 `/about`、一条详情页 `/item/<id>`；
- 检查“回到原文”“复制引用”“事件统计”是否正常；
- Docker 模式还要检查 <http://127.0.0.1:3000> 和容器 `/api/health` 是否一致正常。

## 5. 测试中

- **不要一边跑测试一边在另一个数据库/端口上做破坏性操作**；SQLite、Docker Postgres 和 `test_youzhiyuan.db` 是三套隔离数据。
- 实时采集可能触发 429：降低 limit、设置 API key、使用 `--no-cache` 前先确认当前缓存策略。
- 失败时保留完整日志（终端输出、`docker compose logs`、浏览器控制台），不要只截最后一行。
- 修改了代码但测试失败：先判断是需求错误、测试错误还是数据问题；不要为了通过而删除断言。
- 人工标注、问卷、内测属于需要真实参与者的任务；没有真实数据时只能写“未完成”，不能把银标准标签或模拟数据写成人工结果。

## 6. 每次测试后

### 6.1 停服务

- 在 `uvicorn`、`pnpm dev` / `pnpm start` 的终端分别按 `Ctrl+C`；
- Docker 模式：

  ```powershell
  Set-Location 'C:\Users\Administrator\Documents\docs\邮知源\deploy'
  docker compose stop
  docker compose ps
  ```

  - `docker compose stop`：保留容器和数据，下次 `up -d` 很快；**日常测试完用这个**；
  - `docker compose down`：删除容器，数据仍在 `deploy/data/pg`；改了 compose 配置后再用；
  - `docker compose down -v`：删除数据卷，仅在明确要清库时用；
  - 不需要 Docker 时，可在 Docker Desktop 托盘菜单手动 Quit；它不会自己开机启动。

### 6.2 清理和检查

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源'
Get-NetTCPConnection -LocalPort 3000,8000 -ErrorAction SilentlyContinue |
  Select-Object LocalPort,State,OwningProcess
git status
```

- 关闭测试产生的浏览器标签、临时终端和调试会话；
- `backend/test_youzhiyuan.db` 是 pytest 临时库，可不保留；不要误删 `backend/youzhiyuan.db`（本地演示数据）；
- 不要把测试快照/临时日志误当正式数据提交；需要保留的结果写进 `docs/reports/`。

### 6.3 记录结果

- 把对比实验、消融、内测或失效演练结果写到 `docs/reports/`；
- 如果本次改变了用户可见功能或修复了问题，更新 `CHANGELOG.md`（未发布部分）；
- 如果本次只是排查，至少留下问题和结论，方便写技术报告。

## 7. 每次开发结束（收工）

```powershell
Set-Location 'C:\Users\Administrator\Documents\docs\邮知源'
git status
git diff --stat
```

1. 运行与改动相关的测试（最低：`pytest -q`；改前端再加 `pnpm typecheck`、`pnpm build`）；
2. 检查是否误提交：`.venv`、`node_modules`、`.next`、`deploy/data`、`.env`、`*.db`、API key；
3. 更新文档：功能/接口变化更新 README 或相应报告；版本变化更新 `CHANGELOG.md`；
4. 提交并推送：

   ```powershell
   git add -A
   git commit -m "feat(scope): 一句话说明"
   git push
   ```

5. 确认没有常驻服务占用端口；
6. 关掉 VS Code 前检查未保存文件。

## 8. 发布版本与写版本说明

每次准备发一个可交付版本时：

1. 从 `main` 创建发布分支或确认工作区干净；
2. 同时更新以下版本号：
   - `VERSION`
   - `backend/app/__init__.py` 的 `__version__`
   - `backend/app/config.py` 的 `app_version`
   - `frontend/package.json` 的 `version`
3. 在 `CHANGELOG.md` 顶上增加：

   ```markdown
   ## [0.8.0] - 2026-12-19
   ### 新增
   ### 变更
   ### 修复
   ### 已知限制
   ```

4. 在 `docs/releases/v0.8.0.md` 写面向使用者的版本说明（可直接粘贴到 GitHub Release）：
   - 这一版能做什么；
   - 与上一版相比新增/修复了什么；
   - 升级时需要注意什么；
   - 已知限制。
5. 跑完整测试 + 前端构建；
6. 提交并打 tag：

   ```powershell
   git add -A
   git commit -m "release: v0.8.0"
   git tag -a v0.8.0 -m "v0.8.0"
   git push origin main --follow-tags
   ```

   首次推送会调用 Git Credential Manager，用浏览器登录 GitHub 账号 `WLE-SAP` 即可；不要把 PAT、密码写进 remote URL、脚本或文档。

7. 在 GitHub 仓库的 **Releases → Draft a new release** 选择 tag `v0.8.0`，粘贴
   `docs/releases/v0.8.0.md` 作为版本说明；或在已登录 GitHub CLI 的机器上：

   ```powershell
   gh release create v0.8.0 --title "v0.8.0" --notes-file docs/releases/v0.8.0.md
   ```

8. 发布后检查 GitHub Actions / 仓库首页 README 是否显示正确。

**版本说明必须写“已知限制”**。本项目的边界是：不判断内容真伪、不抓登录/付费内容、不转存全文；人工标注、50 人内测、演示视频等未完成事项不能写成已完成。

## 9. 常见故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| `failed to connect to the docker API ... docker_engine` | Docker Desktop 未启动 | 手动打开 Docker Desktop，等 Engine running；检查 `docker compose ps` |
| WSL 提示“WSL2 无法启动，因为未启用虚拟化” | Windows 功能启用后未重启 | 重启 Windows；确认 `wsl --status` 正常再启动 Docker |
| `docker: command not found` | 新安装后当前终端 PATH 未刷新 | 打开新终端；确认 Docker Desktop 已安装并在 `C:\Program Files\Docker\Docker\resources\bin` |
| 端口 3000/8000 被占用 | 上次服务没停或本地与 Docker 同时运行 | `Get-NetTCPConnection -LocalPort 3000,8000`；停止旧进程或容器 |
| `connection refused` | 后端/前端未启动，或 8000 没起 | 分别检查 `/api/health` 和浏览器控制台；按第 2 节重启服务 |
| `command not found: pnpm` | Node/pnpm 未安装或当前终端 PATH 未刷新 | 确认 `node --version`、`pnpm --version`；安装 Node LTS 后 `npm install -g pnpm@11.28.5` |
| `.venv` 报找不到模块/路径不对 | 目录移动后旧 venv 仍引用旧路径 | 删除 `backend/.venv` 后用系统 Python 重新创建并安装 requirements |
| Alembic 报 “Target database is not up to date” | 模型更新但未升级数据库 | 在 `backend/` 跑 `alembic upgrade head`；必要时先生成 revision |
| 测试报数据库表缺失 | 测试库被删/初始化失败 | 重新跑 `pytest`；测试会自动建表；本地开发库跑 `python -m app.cli init-db` |
| 检索为空但页面没报错 | 数据库无数据或筛选过严 | `python -m app.cli stats`；重置筛选；`python -m app.cli seed` |
| `429 Too Many Requests` | 数据源限流，不是断网 | 降低 limit、配置 API key、等一会儿重试；不要连续轰炸接口 |
| 前端 build 报找不到 `styled-jsx`/`useContext` | 依赖版本不匹配或 `node_modules` 损坏 | 使用锁定版本；`pnpm install --frozen-lockfile`；必要时删 `node_modules` 重装 |
| `docker compose down -v` 后数据全没了 | 删除了 Postgres 数据卷 | 用备份恢复；日常使用 `docker compose stop`，不要用 `-v` |
| `git push` 提示 `could not read Username` | 本机没有保存 GitHub 凭据 | 在项目根目录执行 `git push`，按 Git Credential Manager 浏览器提示登录 `WLE-SAP`；不要跳过登录或把密码写进命令 |

## 10. 最小检查清单

### 开发前

- [ ] `git pull --rebase` 成功，`git status` 清楚
- [ ] Docker Desktop 只在需要时手动启动，Engine running
- [ ] 要用的服务已启动（本地或 Docker），端口不冲突
- [ ] VS Code Python 解释器指向 `backend\.venv\Scripts\python.exe`
- [ ] Node/pnpm 可用

### 测试前

- [ ] 已选好模式 A 或模式 B，不会同时占用 3000/8000
- [ ] 数据库迁移已执行，演示数据/快照已导入
- [ ] `.\.venv\Scripts\python.exe -m pytest -q` 通过
- [ ] `pnpm typecheck`、`pnpm build` 通过
- [ ] `/api/health` 正常，关键检索和详情页冒烟通过

### 测试后 / 收工

- [ ] 开发服务器已 Ctrl+C
- [ ] Docker 已 `docker compose stop`，端口已释放
- [ ] 测试产物和日志已判断是否保留
- [ ] `git status` 无敏感文件、无虚拟环境/数据库误入
- [ ] 相关测试通过，文档/CHANGELOG 已更新
- [ ] 已 commit 并 push

### 发布前

- [ ] `VERSION`、后端版本、前端版本三处一致
- [ ] `CHANGELOG.md` 和 `docs/releases/vX.Y.Z.md` 已写
- [ ] 全量测试 + 前端构建通过
- [ ] 打了 `vX.Y.Z` tag 并推送
- [ ] GitHub Release 版本说明已发布

