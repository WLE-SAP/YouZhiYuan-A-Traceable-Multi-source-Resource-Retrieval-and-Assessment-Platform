# 邮知源 · 每日开工 / 收工手册（Linux 原版归档）

> **归档说明**：本文件是仓库 `0.7` 时期的 Linux/WSL 每日流程。`v0.8.0` 起请使用根目录 `DAILY.md`（Windows + VS Code + Docker Desktop，且 Docker 不设开机启动）。

> 一页纸，配合 [HANDBOOK.md](../../HANDBOOK.md) 用。手册讲"每一步怎么做"，这份只讲"每天开始和结束时做什么"。
>
> 项目根目录：`~/文档/docs/邮知源`
>
> **有三样东西是手动的，关机就没了**：Docker 容器、Python 虚拟环境、开发服务器。忘了开就会遇到 `connection refused` 或 `command not found`。

---

## 0. 一页速查（背下来这三段）

**开工**

```bash
cd ~/文档/docs/邮知源/deploy && docker compose up -d && docker compose ps   # ① 起数据库+缓存，看到两个 Up
cd ../backend && source .venv/bin/activate                                 # ② 激活 Python 环境，提示符出现 (.venv)
uvicorn app.main:app --reload                                              # ③ 起后端（阶段 0.7 之后才 main.py），浏览器开 127.0.0.1:8000/docs
```

**干活时新开一个终端**

```bash
cd ~/文档/docs/邮知源/backend && source .venv/bin/activate
```

**收工**

```bash
# ① 在跑 uvicorn / npm run dev 的终端里按 Ctrl+C
cd ~/文档/docs/邮知源 && git add -A && git commit -m "今日进度" && git push   # ② 提交并推送
cd deploy && docker compose stop                                            # ③ 停容器，数据保留
```

---

## 1. 开工流程（约 2 分钟）

### 第 1 步：打开项目

```bash
cd ~/文档/docs/邮知源
code .
```

- 昨天在别的机器上推过代码 → 先 `git pull --rebase`
- 只改文档 / 写报告的话，**第 2、3、4、5 步都不用做**：不起容器、不开服务也能写 md，写完直接跳到「收工」的第 3 步提交即可

### 第 2 步：起数据库和缓存

```bash
cd ~/文档/docs/邮知源/deploy
docker compose up -d
docker compose ps
```

**做完看到**：`youzhiyuan-db-1` 和 `youzhiyuan-redis-1` 都是 `Up`。看到 `Exited` 就是没开。

起不来就看日志：`docker compose logs -f db`（`Ctrl+C` 退出日志）。

### 第 3 步：激活 Python 环境

**每个新终端都要做一次**，不是做一次管一天。

```bash
cd ~/文档/docs/邮知源/backend
source .venv/bin/activate
```

**做完看到**：提示符前面出现 `(.venv)`，并且

```bash
which python    # → /home/wle/文档/docs/邮知源/backend/.venv/bin/python
```

指到 `/usr/bin/python` 就是没激活，后面跑 `alembic`、`uvicorn` 都会莫名其妙报错。

### 第 4 步：起后端

```bash
uvicorn app.main:app --reload
```

- 这个终端会被占住，别在里面干别的；新开一个终端做事
- 浏览器打开 <http://127.0.0.1:8000/docs> 看接口

### 第 5 步（阶段 4 之后才有）：起前端

```bash
cd ~/文档/docs/邮知源/frontend
npm run dev
```

打开 <http://localhost:3000>。这个终端同样常驻。

---

## 2. 干活时的习惯

| 场景 | 该做的事 |
|---|---|
| 新开终端 | 第一件事 `source .venv/bin/activate` |
| 跑任何命令前 | `which python` / `which alembic`，确认在 `.venv` 里 |
| 报 `connection refused` | `cd deploy && docker compose ps`，不是 `Up` 就 `up -d` |
| 报 `command not found: uvicorn` | 没激活 venv |
| 改了 `app/models/tables.py` | 才需要 `alembic revision --autogenerate -m "..."` + `alembic upgrade head` |
| 只想改文档 / 写报告 | 不用起容器，只要 VS Code |

**端口占用表**（排查冲突时看）：

| 端口 | 谁在用 |
|---|---|
| 5432 | PostgreSQL（容器） |
| 6379 | Redis（容器） |
| 8000 | uvicorn（后端） |
| 3000 | Next.js（前端，阶段 4 起） |

---

## 3. 收工流程（约 3 分钟）

### 第 1 步：停开发服务器

在跑 `uvicorn` 和 `npm run dev` 的终端里分别按 **`Ctrl+C`**。

### 第 2 步：停容器（数据不会丢）

```bash
cd ~/文档/docs/邮知源/deploy
docker compose stop
```

| 命令 | 容器 | 数据 `deploy/data/pg` | 什么时候用 |
|---|---|---|---|
| `docker compose stop` | 保留，只是停 | 保留 | **每天收工用这个** |
| `docker compose down` | 删掉 | 保留 | 改了 compose 配置、想彻底重来 |
| `docker compose down -v` | 删掉 | **删掉** | 慎用，等于清库 |

### 第 3 步：提交并推送代码

```bash
cd ~/文档/docs/邮知源
git status                 # 先看清楚要提交什么
git add -A
git commit -m "阶段0: 资源表迁移完成"
git push
```

- 提交前扫一眼 `git status`，**不该出现** `.venv/`、`node_modules/`、`deploy/data/`（`.gitignore` 已经排除）
- `附件2：...docx` 这类大文件不要进仓库，放到别处或加进 `.gitignore`
- `git push` 要 GitHub 账号；提示密码时用 **Personal Access Token**，不是登录密码
- **只 commit 不 push 等于没备份**，换机器就白干

### 第 4 步：关掉 VS Code

- 看标签页上有没有小圆点（未保存文件），有就先 `Ctrl+S`
- 直接关窗口即可，`.venv`、容器都不影响

### 第 5 步（可选）：确认真的停了

```bash
cd ~/文档/docs/邮知源/deploy && docker compose ps
```

显示 `Exited` 或者没有正在运行的服务，就说明干净了。

---

## 4. 常见报错对照表

| 报错 / 现象 | 真正原因 | 一句话处理 |
|---|---|---|
| `connection refused ... port 5432` | 容器没开（关机后不会自启） | `cd deploy && docker compose up -d` |
| `ImportError: cannot import name 'DeclarativeBase'` | 用了系统的旧 alembic | `source .venv/bin/activate` |
| `command not found: uvicorn` / `alembic` / `pytest` | 同上，没激活 venv | 同上 |
| `permission denied ... docker.sock` | docker 组没进当前终端 | `newgrp docker`，或注销重登 |
| `docker compose ps` 是空表 | compose 文件里少了 `name: youzhiyuan` | 检查文件头，`docker compose config \| head -1` |
| `port is already allocated` | 有旧容器还在占 5432/6379 | `docker ps -a` 找到并 `docker stop <名字>` |
| `ModuleNotFoundError: No module named 'app'` | 脚本不在 `backend/` 下，或没加 `sys.path` 引导 | `cd backend` 再跑，或按手册加三行 `sys.path` |
| `429 Too Many Requests` | OpenAlex 对匿名搜索临时限流，**不是断网** | 等 10–40 秒重试；长期解法是设 `OPENALEX_API_KEY` |
| 命令里冒出 `^[[200~` 或 `bash: :s^[[200~...` | 终端的"括号粘贴"转义被当成命令了（粘贴不是手打） | 改用 `Ctrl+Shift+V` 粘贴；还不行就手打，或 `bind 'set enable-bracketed-paste off'` |
| VSCode 里一堆红色波浪线 | 解释器没选中 `.venv` | `Ctrl+Shift+P` → `Python: Select Interpreter` |
| alembic 说没有变化 | 模型没改，属于正常 | 不用管，直接 `upgrade head` |

---

## 5. 数据与备份

| 东西 | 在哪 | 要备份吗 |
|---|---|---|
| 源代码 | Git + GitHub | 每天 `push` |
| 数据库内容 | `deploy/data/pg`（容器挂载） | 不用提交；重要节点可 `docker compose exec db pg_dump -U postgres youzhiyuan > backup.sql` |
| 采集快照 / 标注集 | `docs/` 下 | 提交进仓库 |
| 报告、文档 | `docs/reports/`、根目录 md | 提交进仓库 |
| `.venv`、`node_modules` | 本地 | 不用备份，`pip install -r requirements.txt` / `npm install` 能重建 |

---

## 6. 一句话总结

**开工三件事：起容器 → 激活 venv → 起服务。**
**收工三件事：停服务 → 停容器 → push 代码。**
