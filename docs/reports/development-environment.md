# VS Code 与 Docker 开发环境配置记录

- 配置日期：2026-12-19
- 主机：Windows 11 专业版（Build 28000）

## VS Code

- 版本：1.151.0（用户级安装）
- 已安装扩展：
  - Python、Pylance、Debugpy、Python Environments
  - Ruff
  - ESLint、Prettier
  - Tailwind CSS IntelliSense
  - Docker、Containers
  - WSL、Dev Containers
  - YAML
  - SQLite Viewer
  - Even Better TOML
  - REST Client
- 工作区配置：
  - `.vscode/extensions.json`：推荐扩展清单
  - `.vscode/settings.json`：Python 解释器 `.venv`、Pytest、ESLint、Tailwind、Compose YAML 校验等
  - `.vscode/launch.json`：FastAPI、pytest、Edge 前端调试与全栈组合
  - `.vscode/tasks.json`：后端/前端/测试/Docker 任务
  - 根目录 `api-examples.http`：REST Client 请求示例

## 系统工具

- Python：3.12.10（系统安装，后端使用项目内 `.venv`）
- Node.js：26.15.1（LTS）
- npm 与 pnpm：pnpm 11.28.5
- Git：2.56.1.windows.2
- PowerShell 执行策略：CurrentUser = RemoteSigned
- 以上工具均不会开机自动运行；Docker Desktop 与 Compose 服务也不自动启动。

## Docker Desktop

- Docker Desktop：4.103.0（winget 标记为已安装；安装日志显示 `Installation succeeded`）
- Docker Client：29.10.2
- Docker Compose：v5.8.1
- 安装路径：`C:\Program Files\Docker\Docker`
- WSL：3.0.5.0（含内核 6.18.58.1）
- Windows 功能：`Microsoft-Windows-Subsystem-Linux`、`VirtualMachinePlatform` 已启用；
  Docker 安装程序同时启用了 `Microsoft-Hyper-V`。
- 启动配置：`bcdedit /set hypervisorlaunchtype auto` 已设置。
- Compose：`deploy/docker-compose.yml` 与生产覆盖文件已通过 `docker compose config --quiet` 校验；
  Compose 项目名设为 `youzhiyuan`，各服务带健康检查，但不配置自动重启策略。
- 本机 `deploy/.env` 已生成（不在版本控制内），包含随机 `ADMIN_TOKEN` 和联系邮箱。
- 自启动已关闭：已删除 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 中的
  `Docker Desktop` 项，并在 `%APPDATA%\Docker\settings-store.json` 中设置 `AutoStart: false`。
- `docker compose ps` 和端口检查目前为空；因为 Windows 尚未重启，Docker 引擎尚未启动。

## 当前阻塞状态与下一步

**需要重启 Windows 一次。** 启用 WSL / 虚拟机平台后，未重启前 `wsl --status` 仍提示
“WSL2 无法启动，因为此计算机上未启用虚拟化”，因此 Docker 引擎目前不能启动。这与 Docker
Desktop 安装本身是否成功无关。

重启后请按顺序执行：

1. 每次需要时手动从开始菜单/桌面快捷方式启动 **Docker Desktop**，等待左下角显示 **Engine running**。
2. 在项目根目录运行：

   ```powershell
   cd deploy
   docker compose up -d --build
   docker compose ps
   ```

3. 打开 <http://127.0.0.1:3000> 与 <http://127.0.0.1:8000/docs> 验证。
4. 若想查看管理接口使用的令牌，读取 `deploy/.env` 的 `ADMIN_TOKEN`。

首次启动 Docker Desktop 可能要求确认许可协议；Windows 11 可能需要弹出 WSL 更新提示，
按提示确认即可。重启前本记录无法替项目完成容器启动验证。

## 目录与开发环境

- 项目已迁移到 `C:\Users\Administrator\Documents\docs\邮知源`；
- 后端已在新目录用系统 Python 3.12 重建 `backend/.venv`，34 项测试通过；
- 前端依赖已用 pnpm 11.28.5 安装，typecheck 与生产构建通过；
- 系统的 Python、Node.js、pnpm、Git 已安装，VS Code 任务可以直接使用；
- Docker Desktop 手动启动，不随 Windows 登录启动；容器需手动 `docker compose up -d`。
