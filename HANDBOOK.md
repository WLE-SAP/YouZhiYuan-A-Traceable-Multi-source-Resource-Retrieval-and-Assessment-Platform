# 邮知源 · 分阶段操作手册

> **版本提示（v0.8.0）**：本手册保留为项目早期规划与 Linux/WSL 参考。当前可运行项目、Windows/VS Code/Docker 开发与测试步骤以根目录 `README.md`、`DAILY.md` 为准；部分阶段目标已提前实现，当前进度见 `CHANGELOG.md` 与 `docs/reports/acceptance-checklist.md`。

照着做就行。每一步都写了**怎么做、敲什么命令、做完看到什么**。看不到预期结果就停下来查，别往下走。

- 时间：2026 年 11 月 — 2027 年 4 月，共 6 个阶段
- 人手：2 人（刘佳东 + 队员）
- 环境：Linux 优先（以 Ubuntu 22.04/24.04 LTS 为准，Debian 12 也能用），命令一律按 bash 写；Windows 请用 WSL2，macOS 基本通用，差异处会标注
- 日常开关：每天开工/收工做什么，看 [DAILY.md](./DAILY.md)（一页纸，两分钟看完）

**目录**

- [开始之前：装环境](#开始之前装环境)
- [配好 VS Code](#配好-vs-code)
- [阶段 0 ｜ 11 月：把空壳搭起来](#阶段-0--11-月把空壳搭起来)
- [阶段 1 ｜ 12 月：抓取做稳、做合规](#阶段-1--12-月抓取做稳做合规)
- [阶段 2 ｜ 1 月：合并重复、建搜索](#阶段-2--1-月合并重复建搜索)
- [阶段 3 ｜ 2 月：打分、排序、验证](#阶段-3--2-月打分排序验证)
- [阶段 4 ｜ 3 月：做成能用的网页](#阶段-4--3-月做成能用的网页)
- [阶段 5 ｜ 4 月：收尾交付](#阶段-5--4-月收尾交付)
- [附：每周检查清单](#附每周检查清单)

---

## 开始之前：装环境

**要装的五样东西**（都装最新稳定版即可）：

1. **Python 3.12** — Ubuntu 24.04 自带 3.12；Ubuntu 22.04 自带 3.10，要按下面的办法补装
2. **VS Code** — 写代码、断点调试、连服务器全靠它（配置见下一节）
3. **Docker Engine + compose 插件** — 用来一键启动数据库（Linux 上没有 Docker Desktop，装官方 Docker Engine）
4. **Node.js 20 LTS** — 前端要用。**别用 `apt install nodejs`**，Ubuntu 22.04 源里那是 12.22.9，见 ④⑤
5. **Git** — 版本管理，别用网盘传代码

**① 基础工具 + Python + Git**：

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip build-essential git software-properties-common
```

**② VS Code**：

```bash
sudo snap install code --classic
```

> 官网下 `.deb` 双击安装也行，但 **snap 和 deb 只能留一个**：各装一份会出现两个 `code` 命令，扩展也互不相通。

**③ Docker Engine**（官方脚本，装完自动注册并启动 systemd 服务）：

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo systemctl enable --now docker
# 当前用户加入 docker 组，之后敲 docker 不用加 sudo；必须重新登录才生效
sudo usermod -aG docker "$USER"
```

**④ Node.js 20 LTS**（用 nvm 装，别用 apt）：

```bash
# 装 nvm：它会把初始化语句写进 ~/.bashrc，重开终端后生效
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
# 当前这个终端先手动加载一次，否则下面 nvm 命令找不到
export NVM_DIR="$HOME/.nvm"; [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
# 国内网络先设镜像，装起来快很多
export NVM_NODEJS_ORG_MIRROR=https://npmmirror.com/mirrors/node
nvm install 20
nvm alias default 20
```

**⑤ 如果你的 `node -v` 是 `v12.22.9`**（Ubuntu 22.04 装完系统基本都这样，必须处理）：

`12.22.9` 是 Ubuntu 22.04 源里 `nodejs` 包的版本，**`apt upgrade` 永远升不上去**，而且这个包**连 `npm` / `npx` 都不带**。后果很直接：`npx create-next-app` 报 `npx: command not found`，就算补装了 npm，Next.js 15 也会因为 Node 太老（要求 ≥ 18.18）直接退出，报 `You are running Node.js v12.22.9`。先确认，再清理，最后用 nvm 重装：

```bash
node -v                                  # v12.22.9 → 就是它
which -a node                            # 出现 /usr/bin/node，说明系统包在抢 PATH
dpkg -l | grep -E '^ii +nodejs'          # 12.22.9~dfsg-1ubuntu3.x 就是系统包
```

```bash
sudo apt remove -y nodejs                # 卸掉系统旧包；看清提示里有没有连带删除，一般没有
hash -r                                  # 清掉 shell 缓存的命令路径
nvm install 20 && nvm alias default 20 && nvm use 20
node -v && npm -v && which node
```

**做完看到**：`v20.x.x`、`10.x.x`、`/home/你的用户名/.nvm/versions/node/v20.x.x/bin/node` 三行都对。如果 `which node` 还是 `/usr/bin/node`，要么系统包没卸干净，要么当前终端没加载 nvm（`source ~/.bashrc` 或重开终端）。

> GitHub 连不上的话，nvm 也可以从国内镜像克隆：`git clone https://gitee.com/mirrors/nvm.git ~/.nvm`（镜像可能滞后，能装上 Node 20 就不用管版本号），再把官方脚本那三行初始化语句（`export NVM_DIR=...`、`. "$NVM_DIR/nvm.sh"`、`. "$NVM_DIR/bash_completion"`）追加到 `~/.bashrc` 末尾。

**Python 版本不足 3.12 时**（Ubuntu 22.04 最常见）：

```bash
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3.12-dev
```

**Debian 12 用不了 deadsnakes**（那是 Ubuntu 的源），改用 pyenv：

```bash
curl -fsSL https://pyenv.run | bash    # 装完按提示把环境变量写进 ~/.bashrc，重开终端
pyenv install 3.12.0 && pyenv global 3.12.0
```

装好以后，把本手册里的 `python3` 全部换成 `python3.12`（建虚拟环境那一步尤其不能漏）。

**验证**（在终端里逐个敲，每个都要有版本号输出）：

```bash
python3 --version        # 期望 3.12.x；用 deadsnakes 的话敲 python3.12 --version
docker --version
docker compose version
node --version           # 必须 v20.x；还是 v12.22.9 就回上面 ⑤
npm --version            # 期望 10.x
git --version
code --version           # 期望 1.9x 或更高
```

**最容易踩的坑**（Linux 上的坑和 Windows 完全不是一批，按出现频率排序）：

- `python: command not found` — Linux 默认只提供 `python3`，`python` 这个名字多数发行版不给。本手册统一写 `python3`，虚拟环境激活后才会出现 `python`。
- `ensurepip is not available` / `No module named venv` — 少装了 `python3-venv`，版本号要对应（`python3.12-venv`，不是笼统的 `python3-venv`）。
- `permission denied while trying to connect to the Docker daemon socket` — 没进 `docker` 组，或者进了组但没重新登录（关掉终端重开，或临时 `newgrp docker`）。
- `docker compose` 报 command not found — 只装了老的独立版 `docker-compose`。用上面脚本会自带插件；单独补齐：`sudo apt install -y docker-compose-plugin`。
- 拉镜像超时（`dial tcp ... i/o timeout`，连 registry-1.docker.io 都连不上）— 两种解法：
  - 配加速：`/etc/docker/daemon.json` 写 `{"registry-mirrors": ["https://docker.m.daocloud.io"]}`，再 `sudo systemctl restart docker`。
  - 临时绕：直接按镜像源拉下来再打回原名（本项目用到的两个镜像）：
    ```bash
    docker pull docker.m.daocloud.io/pgvector/pgvector:pg16
    docker pull docker.m.daocloud.io/library/redis:7-alpine
    docker tag docker.m.daocloud.io/pgvector/pgvector:pg16 pgvector/pgvector:pg16
    docker tag docker.m.daocloud.io/library/redis:7-alpine redis:7-alpine
    docker compose up -d    # 本地已有镜像，不会再联网拉
    ```
    （2026-12 实测 `docker.m.daocloud.io` 可用，`docker.mirrors.ustc.edu.cn` 已失效。）
- 加完 `docker` 组还是 `permission denied` — 组权限只对**新登录的会话**生效。当前终端执行 `newgrp docker` 立刻生效（只影响这个终端），彻底解决要注销重登；VS Code 的集成终端同理，重登后就好。
- `npx: command not found` / `You are running Node.js v12.22.9` — 用的还是系统自带的旧 Node，按上面 ⑤ 卸掉、换 nvm 的 20。
- `nvm` 装了但新终端里 `node -v` 还是 12.22.9 — 三选一：`~/.bashrc` 没生效（重开终端）、系统包没卸、VS Code 继承了旧 PATH（重启 VS Code，见下一节）。
- VS Code 一直显示「正在创建环境 / Creating environment」不动 — 它在等 pip 从 pypi.org 下包（国内常见），不是真死机。`Esc` 取消 → `Ctrl+Shift+P` → `Developer: Reload Window` → 按 Step 0.2 在终端手动 `python3.12 -m venv .venv` → 回来 `Python: Select Interpreter` 选现成的。
- `docker compose ps` 空表，或报 `project name must not be empty` — 项目名没固定，compose 用了目录名：中文目录直接报错，`deploy/` 这种英文目录则悄悄变成 `deploy`（于是看不到已有容器、再 up 还会撞端口）。在 compose 顶部写 `name: youzhiyuan`（Step 0.3 已带），或 `export COMPOSE_PROJECT_NAME=youzhiyuan`。
- 中文路径本身不碍事，但两件事要记住：git 默认把中文文件名显示成 `\346\226\207` 这种转义，`git config --global core.quotepath false` 就正常了；另外 **venv 里写死了绝对路径**（`bin/pip` 的 shebang、`pyvenv.cfg`），所以**改目录名之后 venv 必须重建**，不能只 `mv`。
- `ImportError: cannot import name 'DeclarativeBase' from 'sqlalchemy.orm'`，或 `alembic --version` 显示 1.7.x — 说明你在**系统 Python** 里跑命令了（apt 的 sqlalchemy 1.4 + alembic 1.7），不是 `.venv` 里那套（sqlalchemy 2.1 + alembic 1.20）。`source .venv/bin/activate` 之后 `which alembic` 必须指向 `backend/.venv/bin/alembic`。同理适用于 `uvicorn`、`pytest`、`pip`。

---

## 配好 VS Code

扩展现在就能装（全局生效）；`code` 打开仓库、选解释器、写 `launch.json` 这几步，等 Step 0.1 建好目录、Step 0.2 建好虚拟环境之后再做。

### 装扩展

```bash
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension charliermarsh.ruff
code --install-extension dbaeumer.vscode-eslint
code --install-extension esbenp.prettier-vscode
code --install-extension bradlc.vscode-tailwindcss
code --install-extension ms-azuretools.vscode-docker
```

| 扩展 | 干什么用 | 什么时候开始有用 |
|---|---|---|
| ms-python.python + Pylance | Python 补全、跳转、调试 | 阶段 0 |
| charliermarsh.ruff | Python 检查 + 格式化（比 black/flake8 快） | 阶段 0 |
| ms-azuretools.vscode-docker | 图形界面看容器、日志、进容器 | 阶段 0 |
| dbaeumer.vscode-eslint | 前端语法检查 | 阶段 4 |
| esbenp.prettier-vscode | 前端格式化，保存即整理 | 阶段 4 |
| bradlc.vscode-tailwindcss | Tailwind 类名补全 | 阶段 4 |

先跑 `code --list-extensions` 看看已经有什么，重复的会提示"已安装"，跳过即可。

可选但值得装：`ms-vscode-remote.remote-ssh`（阶段 4 直接连服务器改代码，不用在 ssh 里折腾 vim）、`mtxr.sqltools` + `mtxr.sqltools-driver-pg`（直接浏览 `resources` 表）、`yzhang.markdown-all-in-one`（写报告时目录和预览方便）。

### 打开仓库并选解释器

```bash
cd youzhiyuan
code .
```

1. `Ctrl+Shift+P` → 输入 `Python: Select Interpreter` → 选 `./backend/.venv/bin/python`
2. 状态栏右下角会显示这个路径，之后 `from fastapi import FastAPI` 不再报红

> 不选解释器的典型症状：代码其实能跑，但满屏红色波浪线、补全也不工作——八成是编辑器用了系统 Python 而不是 `.venv`。
>
> 如果命令面板里只给「Create Environment…」而没有现成的 `.venv/bin/python`，**别点创建**：先回 Step 0.2 在终端把 venv 建好，再回来选。VS Code 自己建环境会连带跑 `pip`，源慢的时候会卡很久。

### 工作区设置：`.vscode/settings.json`

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/backend/.venv/bin/python",
  "python.analysis.extraPaths": ["${workspaceFolder}/backend"],
  "python.testing.pytestEnabled": true,
  "editor.formatOnSave": true,
  "[python]": { "editor.defaultFormatter": "charliermarsh.ruff" },
  "[typescript]": { "editor.defaultFormatter": "esbenp.prettier-vscode" },
  "[typescriptreact]": { "editor.defaultFormatter": "esbenp.prettier-vscode" },
  "files.eol": "\n",
  "files.insertFinalNewline": true,
  "files.trimTrailingWhitespace": true,
  "terminal.integrated.defaultProfile.linux": "bash"
}
```

三条容易忽略但很重要的：

- `files.eol: "\n"`：统一 LF 换行，杜绝 CRLF 混进 diff。
- `terminal.integrated.defaultProfile.linux: "bash"`：VS Code 的终端默认可能不是 bash，而 nvm 是写进 `~/.bashrc` 的，用 sh 打开会找不到 `node`。
- `python.defaultInterpreterPath`：省掉每次手动选解释器。

### 断点调试：`.vscode/launch.json`

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI: uvicorn --reload",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": ["app.main:app", "--reload", "--port", "8000"],
      "cwd": "${workspaceFolder}/backend",
      "justMyCode": false
    }
  ]
}
```

按 `F5` 启动，在 `adapters/`、`scoring/` 里点行号左边打断点，请求一到就停住，左侧能看变量。查"这条数据为什么被去重掉了"这类问题，比加 `print` 快十倍。

> `type` 写 `debugpy`；老教程里的 `"type": "python"` 在新版 Python 扩展里已经废弃。

### 把配置提交进仓库

`settings.json`、`launch.json`、`extensions.json` 都提交。队友克隆后 VS Code 会弹"是否安装推荐扩展"，环境直接对齐：

```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "charliermarsh.ruff",
    "dbaeumer.vscode-eslint",
    "esbenp.prettier-vscode",
    "bradlc.vscode-tailwindcss",
    "ms-azuretools.vscode-docker"
  ]
}
```

### 几个常用快捷键

| 操作 | 快捷键 |
|---|---|
| 命令面板（VS Code 所有功能都在这） | `Ctrl+Shift+P` |
| 全仓搜索 | `Ctrl+Shift+F` |
| 集成终端 | `` Ctrl+` `` |
| 跳到定义 / 跳回来 | `F12` / `Alt+←` |
| 打断点 / 启动调试 | `F9` / `F5` |
| 多光标 | `Alt+点击` |

> 如果 `.md` 被设成默认用预览打开（`workbench.editorAssociations`），改文档时右键 → `Reopen Editor With...` → `Text Editor`，否则你只是在看，没在改。

---

## 阶段 0 ｜ 11 月：把空壳搭起来

> 目标：一条命令启动数据库，能把 2 个源的 100 条数据存进去并在网页上看到。
> 这一步会卡两三天，属正常，卡在环境上不是你的问题。

### Step 0.1 建仓库和目录

```bash
mkdir -p youzhiyuan
cd youzhiyuan
git init
```

> 目录名可以叫 `youzhiyuan`，也可以直接用中文（例如 `~/文档/docs/邮知源`）——Linux 全程 UTF-8，Python、pip、npm、git 都不受影响。**下文命令里的 `youzhiyuan` 当成"你的仓库目录"占位符，换成自己的路径就行**。只有一处必须用 ASCII，见 Step 0.3 的 `name:`。

按下面结构建空文件夹（README.md 已有，其余先建空的也行）：

```
youzhiyuan/
├── .vscode/                 ← 编辑器配置（settings / launch / extensions）
├── backend/
│   └── app/
│       ├── adapters/      ← 每个数据源一个文件
│       ├── models/        ← "一条资源"长什么样
│       ├── scoring/       ← 可信度打分
│       ├── api/           ← 对外接口
│       └── jobs/          ← 定时任务
├── frontend/
├── deploy/
└── docs/
    ├── sources/           ← 8 份源接入档案
    ├── label-set/         ← 标注样本
    └── reports/           ← 各种报告
```

### Step 0.2 建 Python 虚拟环境并装依赖

```bash
cd backend
python3.12 -m venv .venv        # 没装 3.12 就写 python3（3.10 也能跑）
source .venv/bin/activate
# 国内先配镜像源，否则 pip 一个包几十秒，看着像卡死
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
pip install fastapi "uvicorn[standard]" sqlalchemy alembic "psycopg[binary]" httpx tenacity redis pydantic-settings loguru feedparser rapidfuzz
pip freeze > requirements.txt
```

> 提示：虚拟环境只对当前终端有效，**每开一个新终端都要先 `cd backend && source .venv/bin/activate`**；退出用 `deactivate`。
>
> 装完在 VS Code 里 `Ctrl+Shift+P` → `Python: Select Interpreter` 选中 `backend/.venv/bin/python`（上一节有步骤），否则 `import fastapi` 会全红。
>
> **别在 VS Code 里点「Create Environment / 创建环境」等它转圈**。新版 Python 扩展创建环境时会顺手跑 `pip`，默认源是 pypi.org，国内经常几十秒才下一个包，界面上就是一个不动的"正在创建环境…"，等十分钟也不会有结果。正确顺序永远是：**终端里先把 venv 建好，再让 VS Code 去"选"这个现成的解释器**。已经卡住了就按 `Esc` → `Ctrl+Shift+P` → `Developer: Reload Window`，然后按上面的命令手动建。

**做完看到**：命令行提示符前面出现 `(.venv)`。

### Step 0.3 用 Docker 起数据库和缓存

在 `deploy/` 下新建 `docker-compose.yml`：

```yaml
# 项目名固定成 ASCII，且必须和下面所有命令所在目录一致。
# 不写这行时 compose 会拿"当前目录名"当项目名：
#   目录是中文（邮知源）→ 报 project name must not be empty
#   目录是 deploy 这种英文名 → 项目名悄悄变成 deploy，看不到已有的 youzhiyuan-* 容器，
#   再 up 一次还会另起一套 deploy-* 抢 5432/6379 端口
name: youzhiyuan

services:
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_PASSWORD: devpass
      POSTGRES_DB: youzhiyuan
    ports:
      - "5432:5432"
    volumes:
      - ./data/pg:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

启动：

```bash
cd ../deploy
docker compose up -d
docker compose ps
```

> Linux 提示：`./data/pg` 是绑定挂载，容器里的 postgres 用户（uid 999）需要有写权限。若第一次启动就报 `Permission denied`（多见于启用了 SELinux 的 Fedora/RHEL，或该目录由 root 创建），把这一行改成 `- ./data/pg:/var/lib/postgresql/data:Z`；也可以改用 Docker 命名卷 `- pgdata:/var/lib/postgresql/data`，再在文件末尾补一段 `volumes: { pgdata: }`。
>
> 项目名为什么必须写死：`docker compose` 默认拿**当前目录名**当项目名。在 `deploy/` 里执行、又不写 `name:` 时，项目名会悄悄变成 `deploy`——`docker compose ps` 是空表（看不到 `youzhiyuan-*` 容器），再 `up` 一次还会另起一套 `deploy-*` 抢 5432/6379。目录名换成中文时则直接报 `project name must not be empty`。所以 `name: youzhiyuan` 这行别删，改名字时保持全小写 ASCII。
>
> `restart: unless-stopped` 这里**故意没写**：容器不会开机自启，什么时候干活什么时候开，笔记本不白占 1G 内存。代价是重启电脑后要手动起。

**每天开工 / 收工**（记住这三条就够）：

```bash
cd ~/文档/docs/邮知源/deploy

docker compose up -d       # 开工：起 db + redis（已在跑则什么都不做）
docker compose ps          # 看一眼：两个都要 Up；显示 Exited 就是没开
docker compose logs -f db  # 排查用，Ctrl+C 退出

docker compose stop        # 收工：停容器、保留数据和容器，下次 up -d 几秒起来
docker compose down        # 删容器（数据仍在 ./data/pg），换配置后想彻底重来用它
docker compose down -v     # 连数据卷一起删，慎用
```

> 判断"要不要先启动"：跑任何连数据库的命令（alembic、uvicorn、采集脚本）之前，先 `docker compose ps`；看到 `Up` 才能连上，否则报 `connection refused`。

**做完看到**：`docker compose ps` 里两个服务都是 `running`。

**开向量插件**（只做一次）：

```bash
docker compose exec db psql -U postgres -d youzhiyuan -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

看到 `CREATE EXTENSION` 就成功了。

### Step 0.4 定义"一条资源"长什么样

在 `backend/app/models/` 下新建 `resource.py`：

```python
from datetime import date
from enum import Enum
from pydantic import BaseModel, HttpUrl


class ResourceKind(str, Enum):
    course = "course"     # 课程学习资料
    contest = "contest"   # 竞赛备赛资料
    paper = "paper"       # 文献


class ResourceItem(BaseModel):
    source: str                      # 数据源标识，如 openalex
    source_id: str                   # 该源内的唯一 id
    title: str
    url: HttpUrl
    kind: ResourceKind
    published_at: date | None = None
    updated_at: date | None = None
    need_login: bool = False         # 要不要登录才能看
    has_fulltext: bool = False       # 能不能直接拿到全文
    summary: str = ""
    lang: str | None = None
```

**为什么先定这个**：后面 8 个源、去重、打分、前端展示全都围绕这套字段。字段乱改，全套要返工。

### Step 0.5 建数据库表

先记住一件事：Step 0.4 的 `ResourceItem` 是 **Pydantic**（管校验和接口），alembic 需要的是 **SQLAlchemy 表类**（管落库）。**两份定义、字段一一对应**，改一边记得同步另一边。

**① 初始化 alembic**（**先激活 venv**，否则跑的是系统 `/usr/bin/alembic`，版本老得连 `DeclarativeBase` 都没有）：

```bash
cd backend
source .venv/bin/activate
which alembic          # 必须输出 .../backend/.venv/bin/alembic；输出 /usr/bin/alembic 就是没激活
alembic init migrations
```

打开 `alembic.ini`，把 `sqlalchemy.url` 改成：

```
postgresql+psycopg://postgres:devpass@localhost:5432/youzhiyuan
```

**② 写表类**：新建 `backend/app/models/tables.py`（字段照 Step 0.4 抄）：

```python
from datetime import date, datetime

from sqlalchemy import (Boolean, Date, DateTime, MetaData, String, Text,
                        UniqueConstraint, func)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "pk": "pk_%(table_name)s",
    })


class Resource(Base):
    __tablename__ = "resources"
    __table_args__ = (
        # 同一源内 source_id 唯一，阶段 0.7 入库时据此 on conflict do nothing
        UniqueConstraint("source", "source_id", name="uq_resources_source_source_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(64), index=True)
    source_id: Mapped[str] = mapped_column(String(256))
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(16), index=True)
    published_at: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    updated_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    need_login: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    has_fulltext: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    summary: Mapped[str] = mapped_column(Text, default="", server_default="")
    lang: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

**③ 让 alembic 认识它**：改 `migrations/env.py` 两行——开头导入 `Base`，把 `target_metadata` 指过去：

```python
from app.models.tables import Base      # ← 加在 import 区

target_metadata = Base.metadata         # ← 原来是 None，必须改
```

> **这一步不做会怎样**：`alembic revision --autogenerate` 会报
> `Can't proceed with --autogenerate option; environment script ... does not provide a MetaData object`。
> 报这个错说明 `target_metadata` 还是 `None`，或者它的 `Base` 里根本没加载到表类。

**④ 生成并执行迁移**：

```bash
alembic revision --autogenerate -m "init resource table"
alembic upgrade head
```

**做完看到**：

```
INFO  [alembic.autogenerate.compare.tables] Detected added table 'resources'
Generating .../migrations/versions/xxxx_init_resource_table.py ... done
INFO  [alembic.runtime.migration] Running upgrade  -> xxxx, init resource table
```

**验证表建上了**：

```bash
docker compose -f ../deploy/docker-compose.yml exec db psql -U postgres -d youzhiyuan -c "\dt"
```

能看到 `resources` 表就对了。

> **报 `connection refused` 怎么办**：先 `docker compose -f ../deploy/docker-compose.yml ps`。本项目容器**不会开机自启**，关机/重启后必须手动 `docker compose -f ../deploy/docker-compose.yml up -d` 再跑 alembic。数据在 `deploy/data/pg` 里，重启不丢。

### Step 0.6 接第一个源（OpenAlex）

在 `backend/app/adapters/` 下新建 `openalex.py`：

```python
import os

import httpx

from app.models.resource import ResourceItem, ResourceKind

BASE = "https://api.openalex.org/works"

MAILTO = os.getenv("OPENALEX_MAILTO", "")      # 带上邮箱走"礼貌池"，限流更宽松（可选）
API_KEY = os.getenv("OPENALEX_API_KEY", "")    # 免费 key，能绕开匿名搜索限流（可选但推荐）


def _build_params(query: str, limit: int) -> dict:
    params = {"search": query, "per-page": limit}
    if MAILTO:
        params["mailto"] = MAILTO
    if API_KEY:
        params["api_key"] = API_KEY
    return params


async def fetch(query: str, limit: int = 25) -> list[ResourceItem]:
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(BASE, params=_build_params(query, limit))
        resp.raise_for_status()
        data = resp.json()

    items = []
    for w in data.get("results", []):
        items.append(
            ResourceItem(
                source="openalex",
                source_id=str(w.get("id", "")),
                title=(w.get("title") or "").strip(),
                url=w.get("doi") or w.get("id"),
                kind=ResourceKind.paper,
                published_at=w.get("publication_date"),
                updated_at=None,
                need_login=False,
                has_fulltext=bool(w.get("open_access", {}).get("is_oa")),
                summary="",
                lang=w.get("language"),
            )
        )
    return items
```

邮箱和 key 都从环境变量读，别写死在代码里（要进 git）。用的时候：

```bash
export OPENALEX_MAILTO="你的邮箱@bupt.edu.cn"     # 可选
export OPENALEX_API_KEY="xxxxx"                   # 可选，申请地址 https://openalex.org/rest-api
```

写个小脚本验证能拿到数据。**脚本必须放在 `backend/` 下面**（比如 `backend/scripts/check_openalex.py`），因为 `app` 这个包在 `backend/` 里：

```python
import asyncio
import sys
from pathlib import Path

# 把 backend/ 加进 sys.path，从哪个目录运行都能 import app.*
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.adapters.openalex import fetch

print(len(asyncio.run(fetch("information retrieval"))))
```

```bash
cd backend
source .venv/bin/activate
python scripts/check_openalex.py
```

**做完看到**：打印 `25` 左右（实测 2 秒左右返回 25 条）。如果是 0，先看返回的 JSON 结构是不是变了。

**两个一定会遇到的报错**：

| 报错 | 原因 | 处理 |
|---|---|---|
| `ModuleNotFoundError: No module named 'app'` | 脚本放在仓库根目录（或 `backend/` 之外的任何地方），`app` 不在 `sys.path` 里 | 把脚本挪到 `backend/` 下，或加上面那三行 `sys.path` 引导；运行时也别忘 `source .venv/bin/activate` |
| `HTTPStatusError: 429 Too Many Requests` | 不是网络不通，是 **OpenAlex 对"匿名搜索"临时限流**。响应体原文：`Anonymous search is temporarily rate-limited while the search cluster is under elevated load.` | 按 `retry-after`（通常 10–40 秒）等一会儿再试，命中率很高；反复无效就去申请免费 key，设 `OPENALEX_API_KEY` |

> 429 出现时**说明网络是通的**——服务器都回你 JSON 了。判断"能不能连上"只看有没有响应，不要把它当成连不上。
>
> 三档应对，从省事到彻底：
> 1. 等一下重试（`backend/scripts/check_openalex.py` 已自动读 `retry-after` 重试 3 次，实测一次就过）；
> 2. 用 `filter` 查询绕开搜索集群，临时验证连通性：
>    ```bash
>    curl -s -o /dev/null -w '%{http_code}\n' \
>      'https://api.openalex.org/works?filter=publication_year:2024&per-page=1'
>    ```
> 3. 申请免费 API key（<https://openalex.org/rest-api> → Settings → API key），`export OPENALEX_API_KEY=xxx` 后不再受限。

> 完整的带重试版本已经写在 `backend/scripts/check_openalex.py`：成功返回 0，被限流返回 2，真失败返回 1。要改业务逻辑直接改它就行。
>
> 脚本名别叫 `test.py`：容易和后面阶段 5 的 pytest 混淆，`check_xxx.py` 更清楚。

> **注意**：这里先只验证"能拿到"，入库放到 Step 0.7。

### Step 0.7 第二个源 + 入库 + 最小页面

1. **再接一个 arXiv**（在 `adapters/arxiv.py`）：

```python
import feedparser
import httpx
from app.models.resource import ResourceItem, ResourceKind

BASE = "http://export.arxiv.org/api/query"


async def fetch(query: str, limit: int = 25) -> list[ResourceItem]:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            BASE, params={"search_query": f"all:{query}", "max_results": limit}
        )
        resp.raise_for_status()
    feed = feedparser.parse(resp.text)     # 注意：arXiv 返回的是 XML，不是 JSON

    items = []
    for e in feed.entries:
        items.append(
            ResourceItem(
                source="arxiv",
                source_id=e.id.rsplit("/", 1)[-1],
                title=e.title.replace("\n", " ").strip(),
                url=e.link,
                kind=ResourceKind.paper,
                published_at=e.published[:10],
                updated_at=e.updated[:10],
                need_login=False,
                has_fulltext=True,
                summary=e.summary.replace("\n", " ").strip()[:500],
                lang="en",
            )
        )
    return items
```

2. **写入数据库**：写一个 `db.py`，用 SQLAlchemy 把 `ResourceItem` 逐条 insert（`on conflict do nothing` 防重复）。

3. **最小页面**：用 FastAPI 起一个 `/search` 接口，返回数据库里的前 20 条；前端先用最简单的 HTML 列表显示（Next.js 放到阶段 4 再搞）。

```bash
uvicorn app.main:app --reload
```

浏览器打开 `http://127.0.0.1:8000/docs`，在 `/search` 里点 "Try it out"。

### 阶段 0 验收清单

- [ ] `docker compose ps` 两个服务 running
- [ ] `alembic upgrade head` 成功，`resources` 表存在
- [ ] `node -v` 是 v20.x（不是 v12.22.9），`npm -v` 有输出
- [ ] OpenAlex 能返回 20 条以上
- [ ] arXiv 能返回 20 条以上
- [ ] 数据能入库，重启程序后数据还在
- [ ] `/docs` 页面能看到 `/search` 接口并返回数据
- [ ] VS Code 里解释器指向 `.venv`，按 F5 能把服务跑起来并在断点停住

八项全勾才进阶段 1，缺一项后面都会返工。

---

## 阶段 1 ｜ 12 月：抓取做稳、做合规

> 目标：8 个源，任意一个挂掉不影响整体；每源一份接入档案。

### Step 1.1 定适配器统一接口

新建 `backend/app/adapters/base.py`：

```python
from abc import ABC, abstractmethod
from app.models.resource import ResourceItem


class BaseAdapter(ABC):
    name: str                 # 源标识，如 openalex
    kind: str                 # course / contest / paper
    min_interval: float = 1.0 # 两次请求最小间隔（秒）

    @abstractmethod
    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        ...
```

规则：**每接一个源，就写一个继承它的文件，不许在别处写抓取逻辑**。这样某个源崩了只影响一个文件。

### Step 1.2 给采集加三样保护

1. **限速**：每个源维护一个最小间隔，用 `asyncio.Lock` + 时间戳控制，简单有效：

```python
import asyncio, time

class RateLimiter:
    def __init__(self, interval: float):
        self.interval = interval
        self._lock = asyncio.Lock()
        self._last = 0.0

    async def wait(self):
        async with self._lock:
            delta = time.monotonic() - self._last
            if delta < self.interval:
                await asyncio.sleep(self.interval - delta)
            self._last = time.monotonic()
```

2. **缓存**：同样的请求 24 小时内不重复发。Redis 键写成 `fetch:{source}:{query}`，值存 JSON，过期时间 86400 秒。

3. **重试**：用 tenacity，失败重试 3 次，间隔递增（1s / 2s / 4s），三次都失败就记日志跳过，不阻塞其他源。

### Step 1.3 合规校验（这一步别省）

在采集前先检查 `robots.txt`：

```python
from urllib.robotparser import RobotFileParser
import httpx


async def allowed(url: str, user_agent: str = "*") -> bool:
    parsed = httpx.URL(url)
    robots_url = f"{parsed.scheme}://{parsed.host}/robots.txt"
    rp = RobotFileParser()
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            rp.parse((await c.get(robots_url)).text.splitlines())
        return rp.can_fetch(user_agent, url)
    except Exception:
        return False        # 拿不到 robots 就当作不允许，宁可少抓
```

**三条硬规矩**（写进代码注释，也写进报告）：
1. 只抓公开可见的页面和开放接口，需要登录的一律不碰
2. 不抓付费数据库（知网、万方、维普等），只从开放接口拿元数据
3. 只存标题、摘要、链接、时间等元数据，不存全文、不转存文件

### Step 1.4 补齐 8 个源

建议的组合（先易后难，纯 JSON 接口优先）：

| 类别 | 建议源 | 难度 | 备注 |
|---|---|---|---|
| 文献 | OpenAlex | 易 | 纯 JSON，字段全 |
| 文献 | arXiv | 易 | XML，用 feedparser |
| 文献 | Crossref | 易 | 纯 JSON，元数据规整 |
| 文献 | Semantic Scholar | 中 | 免费但有限流，要申请 key |
| 课程 | 中国大学 MOOC 公开课程信息 | 中 | 有公开页面，注意只取课程列表 |
| 课程 | 校内公开课表/课程公告 | 中 | 优先找 RSS 或 JSON |
| 竞赛 | 主流学科竞赛官网公告 | 中 | 多为静态页，注意 robots |
| 竞赛 | 开源项目平台（GitHub）公开搜索 | 易 | 官方 API，有频率限制 |

每接一个源，**立刻写一份档案**（见 Step 1.5），别攒到最后。

### Step 1.5 写源接入档案（8 份）

在 `docs/sources/` 下每个源一个 `.md`，模板：

```markdown
# 源：OpenAlex

- 站点：https://api.openalex.org
- 类别：文献
- 授权方式：官方开放接口，免费，建议带 mailto
- robots 结论：接口不适用 robots，允许程序访问
- 频率限制：建议 ≤10 次/秒，本项目设 1 次/秒
- 可获取字段：标题、DOI、发表日期、开放获取状态、语言
- 失效风险：字段结构调整；限流加强
- 失效预案：切 Crossref 同字段映射；本地快照兜底
```

### Step 1.6 做一次失效演练

1. 在配置里把某个源临时禁用
2. 重新跑一次采集 + 检索
3. 确认页面照常显示其他源的结果，只是少了那一个源

**做完记录**：把演练时间、现象、结论写进 `docs/reports/`。

### 阶段 1 验收清单

- [ ] 8 个适配器文件，统一继承 `BaseAdapter`
- [ ] 限速、缓存、重试三样都在跑（日志能看到缓存命中）
- [ ] `robots.txt` 校验生效（故意传一个禁止抓的 URL，应返回 False）
- [ ] 8 份源接入档案齐了
- [ ] 失效演练做完了，有记录
- [ ] 没有任何一个源需要登录才能取数据

---

## 阶段 2 ｜ 1 月：合并重复、建搜索

> 目标：5 万条入库；抽 200 条核对，重复合并准确率 ≥60%。

### Step 2.1 字段归一

写一个 `normalize.py`，把各源脏数据洗干净：

1. 统一全角半角：`unicodedata.normalize("NFKC", s)`
2. 繁体转简体：装 `opencc`（`pip install opencc`）
3. 去掉标题里的噪声：`[pdf]`、`(1)`、多余空格、结尾的句号
4. 时间统一成 `date` 类型，只到日

### Step 2.2 两级去重

**第一级：标题模糊匹配**（快，拦掉大部分）

```python
from rapidfuzz import fuzz

def same_title(a: str, b: str) -> bool:
    return fuzz.token_set_ratio(a, b) >= 90
```

**第二级：内容指纹**（准，处理"标题不同但内容一样"）

```python
from simhash import Simhash

def fingerprint(text: str) -> int:
    return Simhash(text).value

def near_duplicate(h1: int, h2: int, threshold: int = 3) -> bool:
    return bin(h1 ^ h2).count("1") <= threshold   # 汉明距离 ≤3 视为重复
```

**为什么两级**：只用标题会漏（同一份资料中英文标题不同），只用指纹会误伤（短文本指纹不稳）。两级串起来，先用标题挡 80%，再对剩下的算指纹。

### Step 2.3 版本族聚类

同一份资料的多个来源要合成一条，保留所有来源链接。

1. 对标题+摘要算向量，存进 pgvector 的 `vector(512)` 字段
2. 余弦相似度 ≥0.88 的归为同一族
3. 每个族选一个"主条目"：优先官方源、优先有全文、优先更新时间新

**性能提醒**：先用 1000 条测速。CPU 上 bge-small-zh 大约每条 20–50 毫秒，5 万条要跑半小时到一小时，属正常，放定时任务里过夜跑。

### Step 2.4 建检索接口

```python
@router.get("/search")
async def search(
    q: str,
    kind: str | None = None,
    limit: int = 20,
):
    # 1. 关键词检索（先用 PG 的 ILIKE + pg_trgm，后面有需要再换全文索引）
    # 2. 只返回每个版本族的主条目
    # 3. 按相关度排序（阶段 3 再加可信度）
    ...
```

**验证**：同一个关键词在两个源里都有的资料，只出现一次，且卡片上显示两个来源。

### Step 2.5 抽样核对

写个脚本随机抽 200 条，输出成 CSV：`标题A, 标题B, 是否同一份(人工填)`

两人各看 100 条，填完算准确率：`合并正确数 / 200`。低于 60% 就调阈值重来（先动 fuzz 的 90，再动向量的 0.88）。

### 阶段 2 验收清单

- [ ] 5 万条以上入库
- [ ] 检索结果里同一份资料只出现一次，且保留多来源
- [ ] 200 条抽样核对完成，合并准确率 ≥60%
- [ ] 检索接口响应时间 <1 秒（5 万条规模下）

---

## 阶段 3 ｜ 2 月：打分、排序、验证

> 目标：前 10 条里优质资料比例比纯相关性排序高 15% 以上；有消融表。

### Step 3.1 四个维度打分

新建 `backend/app/scoring/score.py`：

```python
from datetime import date

AUTHORITY = {          # 来源权威性，0-1，自己按实际情况定
    "arxiv": 0.8,
    "openalex": 0.8,
    "crossref": 0.75,
    "github": 0.6,
    "unknown": 0.4,
}


def freshness(d: date | None) -> float:
    if not d:
        return 0.3
    days = (date.today() - d).days
    if days < 180:   return 1.0
    if days < 365:   return 0.8
    if days < 730:   return 0.5
    if days < 1825:  return 0.25
    return 0.1


def completeness(item) -> float:
    if item.summary and len(item.summary) > 100:
        return 1.0
    if item.summary:
        return 0.7
    return 0.3


def availability(item) -> float:
    if item.has_fulltext and not item.need_login:
        return 1.0
    if item.need_login:
        return 0.4
    return 0.6


def score(item) -> dict:
    a = AUTHORITY.get(item.source, AUTHORITY["unknown"])
    f = freshness(item.updated_at or item.published_at)
    c = completeness(item)
    v = availability(item)
    total = 0.35 * a + 0.25 * f + 0.2 * c + 0.2 * v
    return {"authority": a, "freshness": f,
            "completeness": c, "availability": v, "total": total}
```

**权重（0.35/0.25/0.2/0.2 那组）先当初始值，Step 3.3 用数据校准。**

### Step 3.2 一句人话说明

别显示"权威性 0.8"，要显示人能看懂的话。用规则模板拼：

```python
def explain(item) -> list[str]:
    notes = []
    if item.source in ("arxiv", "openalex", "crossref"):
        notes.append("来源为学术开放数据库")
    if item.published_at:
        years = (date.today() - item.published_at).days // 365
        notes.append(f"内容为 {years} 年前发布" if years >= 1 else "内容为近一年发布")
    if not item.summary:
        notes.append("缺少摘要，需自行核实")
    if item.need_login:
        notes.append("需登录后查看")
    return notes
```

**规则先跑通，有余力再用大模型润色。** 大模型只负责把这几句话说得顺，不许它自己加判断。

### Step 3.3 建标注集（200 条）

1. 从库里随机抽 200 条，覆盖三个类别
2. 标注三档：`2=优质`（权威、完整、可用）、`1=一般`、`0=低质`（无来源、过时、拼凑）
3. 两人各标 100 条，**交叉复核 20 条**，看两人判断差异大不大

CSV 格式：

```
id,title,source,published_at,label
```

**想省时间就先用 P@10**：只标"能不能用"（好/坏两档），计算前 10 条里好用资料的比例。NDCG 需要三档标注，有余力再上。

### Step 3.4 校准权重

思路很简单：**在标注集上试不同的权重组合，选效果最好的那组**。

```python
from itertools import product

best = None
for w in product([0.2,0.25,0.3,0.35,0.4], repeat=4):
    if abs(sum(w) - 1.0) > 0.01:
        continue
    score_now = evaluate(w, labeled_data)      # 返回 P@10
    if best is None or score_now > best[1]:
        best = (w, score_now)
print(best)
```

**做完看到**：打印出一组权重和对应的 P@10，把它写进配置文件。

### Step 3.5 对比实验 + 消融

三组对比，写进报告：

| 组 | 排序方式 | P@10 |
|---|---|---|
| 基线 | 纯相关性（不分可信度） | ? |
| 实验 | 相关性 + 可信度融合（你的方案） | ? |
| 对照 | 只按可信度排（不看相关性） | ? |

消融：分别把四个维度各去掉一个，看 P@10 掉多少。掉得多的说明有用，掉不动的说明可以精简。

**这一步是评审最看重的地方**，表格要放进报告和答辩 PPT。

### 阶段 3 验收清单

- [ ] 四维打分能跑，配置文件可调权重
- [ ] 每条结果有一句人话说明
- [ ] 200 条标注集完成，有交叉复核记录
- [ ] 权重用数据校准过，不是拍脑袋
- [ ] 对比实验表格：融合排序比基线高 15% 以上
- [ ] 消融表：四个维度各自的贡献

---

## 阶段 4 ｜ 3 月：做成能用的网页

> 目标：50 人内测，2 秒内出结果，满意度 4 分以上。

### Step 4.1 建前端项目

**先确认 Node 版本**：`node -v` 必须是 `v20.x`（Next.js 15 要求 ≥ 18.18）。如果还是 `v12.22.9`，`npx` 会直接 `command not found`，回「开始之前」的 ⑤ 换成 nvm 的 20，别在这里跟它较劲。

```bash
cd youzhiyuan
npx create-next-app@latest frontend --typescript --tailwind --app --eslint
cd frontend
npx shadcn@latest init
npx shadcn@latest add button card badge input
npm install recharts
```

> `npm` 慢的话在 `frontend/` 下执行一次 `npm config set registry https://registry.npmmirror.com`（只影响本机用户，别写进仓库）。

### Step 4.2 页面结构

只做三页，别贪多：

1. **检索页** `/` — 搜索框 + 类别筛选 + 结果列表
2. **结果卡片**（组件）— 标题、来源、时间、四维条、说明、回到原文按钮
3. **详情页**（可选）`/item/[id]` — 完整的说明与所有来源链接

结果卡片必须有的四样（评审就看这个）：

```tsx
<Card>
  <CardHeader>
    <CardTitle>{item.title}</CardTitle>
    <div className="flex gap-2">
      <Badge>{item.source}</Badge>
      <Badge variant="outline">{item.published_at}</Badge>
      {/* 可信度徽标：总分 >0.75 绿色，0.5-0.75 黄色，<0.5 灰色 */}
      <Badge>{scoreLabel(item.score.total)}</Badge>
    </div>
  </CardHeader>
  <CardContent>
    {/* 四维条 */}
    <RadarChart data={dimensions} />
    {/* 人话说明 */}
    <ul>{item.notes.map(n => <li>{n}</li>)}</ul>
    <a href={item.url} target="_blank" rel="noopener">回到原文</a>
  </CardContent>
</Card>
```

### Step 4.3 三个场景模板

页面上放三个按钮，点了自动带参数：

| 模板 | 带的参数 |
|---|---|
| 课程复习 | 类别=course，时间限近 3 年，优先有全文 |
| 竞赛备赛 | 类别=contest，优先官方来源 |
| 入门科研 | 类别=paper，优先开放获取 |

### Step 4.4 内测（提前三天开始张罗人）

**任务设计**（每人做 3 个）：

1. 找一份能直接用的某课程复习资料
2. 找一份某竞赛的官方通知或往年题目
3. 找一篇某方向的入门综述

**记两件事**：完成一个任务花了多久、找到的东西能不能用（能/不能）。

**问卷 5 题**（用腾讯问卷或金数据，10 分钟能建好）：
1. 和一个一个平台搜相比，这个省时间吗（1-5）
2. 结果的可信度说明对你有帮助吗（1-5）
3. "回到原文"按钮你用过吗（用过/没用过）
4. 最想加的功能是什么（开放题）
5. 总体满意度（1-5）

### Step 4.5 埋点

建一张 `events` 表，最少这四个字段：

```
query, clicked_url, dwell_ms, created_at
```

前端在点击"回到原文"时上报。**用途**：报告里能说"用户平均在第 3 条结果上点击"，比空口说好用有说服力。

### Step 4.6 部署上线

```bash
# 服务器上（Ubuntu 22.04，2 核 4G，已按「开始之前」装好 Docker + compose 插件）
git clone 你的仓库
cd youzhiyuan/deploy
docker compose -f docker-compose.prod.yml up -d
```

> 服务器上如果还没重新登录过，`docker` 命令前面要加 `sudo`；或者先 `sudo usermod -aG docker "$USER"` 再重开终端。

Caddy 直接用 apt 装（`sudo apt install -y caddy`，或者把它也写进 `docker-compose.prod.yml` 当一个服务），反代到后端并自动申请 HTTPS；前端 `npm run build` 生成的静态文件交给 Caddy 托管。

### 阶段 4 验收清单

- [ ] 检索页能用，结果卡片四项信息齐全
- [ ] 三个场景模板可点
- [ ] "回到原文"能跳转
- [ ] 50 人完成内测，问卷回收 ≥40 份
- [ ] 95% 请求 2 秒内返回
- [ ] 满意度 ≥4.0/5
- [ ] 有 `events` 表数据，能算平均点击位次

---

## 阶段 5 ｜ 4 月：收尾交付

> 目标：仓库别人能跑起来，报告交稿，视频能用。

### Step 5.1 性能优化

1. 检索接口加 Redis 缓存（同样的查询 10 分钟内直接返回）
2. 数据库加索引：`title` 上建 `pg_trgm` 索引，`kind`、`published_at` 建普通索引
3. 用 `EXPLAIN ANALYZE` 看慢查询，别凭感觉优化

### Step 5.2 加"导出引用"

一键复制 GB/T 7714 格式：

```
作者. 题名[EB/OL]. (2025-09-01)[2027-04-01]. https://example.com.
```

这是学术场景的加分项，评审会记住。

### Step 5.3 写报告（3 月就开始攒素材）

结构照申请书来，别另起一套：

1. 项目背景与目标
2. 同类项目分析（835 个结题项目那组数据放这儿）
3. 系统设计（字段设计、采集架构、打分模型）
4. 实验与结果（对比表、消融表、内测数据）
5. 局限与改进方向（**必须写，评审最认这个**）
6. 参考文献

### Step 5.4 演示视频（3–5 分钟）

脚本：

1. 0:00–0:30 讲问题（一个平台一个平台搜有多烦）
2. 0:30–1:30 演示检索，展示跨源结果合并
3. 1:30–2:30 演示可信度说明与"回到原文"
4. 2:30–3:30 展示对比实验数据
5. 3:30–4:00 讲局限和下一步

**录之前准备本地数据快照**，别现场联网。

### Step 5.5 仓库整理

```bash
# 确认全新环境能跑起来
git clone 你的仓库 test-clone
cd test-clone/deploy
docker compose up -d
```

把 `.vscode/` 下的 `settings.json`、`launch.json`、`extensions.json` 一起提交，新人克隆后按提示装推荐扩展，环境就对齐了（`.venv/`、`node_modules/`、`deploy/data/` 记得写进 `.gitignore`，别提交）。

README 里补一段"五分钟跑起来"的说明，评审或后人一看就能跑。

### 阶段 5 验收清单

- [ ] 慢查询优化完，P95 仍在 2 秒内
- [ ] 导出引用功能可用
- [ ] 技术报告 ≥1.5 万字，含对比表与消融表
- [ ] 内测报告完成
- [ ] 演示视频 3–5 分钟，断网可播
- [ ] 全新克隆能一条命令跑起来
- [ ] 仓库里有 `.vscode/` 配置，克隆后按提示装扩展即可调试
- [ ] 代码有基本测试（关键路径 pytest）

---

## 附：每周检查清单

每周五花 10 分钟过一遍，写进仓库 issue：

- [ ] 这周定的三个目标完成了几个
- [ ] 有没有新增的坑（写进 `docs/reports/` 的周记）
- [ ] 数据源有没有挂的（跑一次失效检查）
- [ ] 代码提交了吗，队友能拉到吗
- [ ] 下周三个目标是什么

**两周必须产出一个能打开看的版本**，哪怕功能残缺。攒着不交付是学生项目最常见的死法。
