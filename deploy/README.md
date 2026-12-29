# Docker Compose 部署与迁移

在项目根目录执行以下命令。需要 Docker Engine / Docker Desktop（Windows 使用 Linux 容器模式），以及 Docker Compose v2 或更高版本。首次构建需联网下载镜像、Python 和 npm 依赖；生成行程需联网访问模型、高德和图片服务。

## 首次部署

下载默认使用中国大陆镜像源：基础镜像（Python、Node、Nginx、MySQL）通过 DaoCloud 加速，Python 库和高德 MCP 依赖优先使用华为云 PyPI 镜像，失败后改用清华 PyPI 镜像，前端 npm 依赖使用 npmmirror。前端构建时同时替换锁文件中的官方包下载地址，保留版本和完整性校验。无需在宿主机安装依赖，也无需修改 Docker Desktop 的全局镜像设置。

可在 `deploy/.env` 用 `DOCKER_LIBRARY`、`PYPI_INDEX_URL`、`PYPI_FALLBACK_INDEX_URL`、`NPM_REGISTRY` 更换下载源。如果镜像源暂未同步某个版本或不可用，可分别切回 `docker.io/library`、`https://pypi.org/simple`、`https://registry.npmjs.org` 后重试。更改源后仍使用下面相同的构建启动命令。

```powershell
Copy-Item deploy/.env.example deploy/.env
```

编辑 `deploy/.env`，至少填写两项 MySQL 密码、认证签名密钥、模型 Key、高德 Web 服务 Key 和高德 Web 端 JS Key。可以在 PowerShell 中执行下面的命令三次，分别生成数据库用户密码、root 密码和认证签名密钥：

```powershell
docker run --rm m.daocloud.io/docker.io/library/python:3.12-slim python -c "import secrets; print(secrets.token_hex(32))"
```

这套部署只读取显式指定的 `deploy/.env`，无需修改开发环境的三个 `.env`。真实密钥不要提交 Git。前端 JS Key 会随网页公开，这是浏览器地图的正常工作方式；应在高德控制台配置实际访问域名和所需安全设置。前端 JS Key 在构建时写入网页，修改后需要重新构建前端。

```powershell
docker compose --env-file deploy/.env config --quiet
docker compose --env-file deploy/.env up -d --build --wait --wait-timeout 300
docker compose --env-file deploy/.env ps
```

访问 http://localhost:5173；API 可通过 `http://127.0.0.1:8001` 访问。其他电脑可使用 `http://部署电脑的IP:5173`（需允许防火墙放行网页端口）。修改 `WEB_PORT` 可以更换前端对外端口。前端使用同源 `/api`，无需把后端地址写进前端。后端容器的 8000 端口映射到宿主机 8001，MySQL 仍只在 Docker 网络中使用。

MySQL 就绪后，后端自动执行 `alembic upgrade head`，成功才启动 API；随后启动 Nginx。账号和行程保存在当前 Compose 项目的 `mysql_data` 卷中，与现有开发数据库卷分开，首次部署是空数据库。首次启动后检查注册、登录、保存历史、地图与旅行生成是否正常。

## 日常操作

```powershell
# 查看运行日志
docker compose --env-file deploy/.env logs --tail 100 -f
# 更新代码或配置后重新构建并启动
docker compose --env-file deploy/.env up -d --build --wait --wait-timeout 300
# 停止并保留数据库
docker compose --env-file deploy/.env down
```

不要给 `down` 添加 `-v`，除非明确要删除数据库。MySQL 初始化变量仅在空数据目录首次启动时生效；已有卷的密码不会随着 `.env` 改动而更新。修改密码需要同时在 MySQL 中修改对应用户。

## 备份和迁移已有数据

先停止页面操作并停止后端，避免备份期间写入。以下导出通过容器内文件完成，避免 Windows PowerShell 重定向改变 SQL 编码。

```powershell
docker compose --env-file deploy/.env stop frontend backend
docker compose --env-file deploy/.env exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump -u trip_planner --single-transaction --no-tablespaces --set-gtid-purged=OFF trip_planner > /tmp/trip-planner.sql'
docker compose --env-file deploy/.env cp mysql:/tmp/trip-planner.sql ./trip-planner.sql
docker compose --env-file deploy/.env exec -T mysql rm /tmp/trip-planner.sql
docker compose --env-file deploy/.env up -d --wait --wait-timeout 300
```

把代码、`deploy/.env` 和 `trip-planner.sql` 安全复制到新电脑。数据库备份包含账号密码和历史行程，应作为私密文件保存。新电脑先启动 MySQL，再导入（仅对空数据库或明确要恢复的数据库操作；SQL 备份会替换同名表）：

```powershell
docker compose --env-file deploy/.env up -d mysql --wait --wait-timeout 300
docker compose --env-file deploy/.env cp ./trip-planner.sql mysql:/tmp/trip-planner.sql
docker compose --env-file deploy/.env exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u trip_planner trip_planner < /tmp/trip-planner.sql'
docker compose --env-file deploy/.env exec -T mysql rm /tmp/trip-planner.sql
docker compose --env-file deploy/.env up -d --build --wait --wait-timeout 300
```

若要迁移本机原有的独立容器 `helloagents-trip-planner-mysql`，可以使用数据库管理工具导出 `trip_planner` 库，再按上述导入流程恢复；不要直接把开发数据库的数据卷挂给新的数据库实例。

## 携带已构建镜像

旧电脑完成构建后，可把全部服务镜像导出，避免新电脑再次构建。地图 JS Key 已固化在前端镜像中。

```powershell
docker save -o trip-planner-images.tar (docker compose --env-file deploy/.env config --images)
```

在新电脑（相同 CPU 架构）复制代码、配置和镜像文件后执行：

```powershell
docker load -i trip-planner-images.tar
docker compose --env-file deploy/.env up -d --no-build --pull never --wait --wait-timeout 300
```

镜像不包含数据库卷。需要已有数据时仍要执行 SQL 导出与导入。镜像已预装高德 MCP 工具，但业务 API 调用仍需联网。

## 故障定位

`docker compose --env-file deploy/.env ps` 查看哪个服务异常，再使用 `logs --tail 100 mysql` 或 `logs --tail 100 backend` 查看日志。数据库异常优先检查密码是否与现有卷一致；后端异常检查迁移日志和 API 配置。生成行程时，Nginx 已关闭响应缓冲并允许长连接。公网部署时应在入口配置 HTTPS。
