# StyleMate 单机部署准备

本配置使用单实例 SQLite。容器只监听宿主机回环地址，前端与后端共用一个入口。本地开发仍然双击 start-local.cmd，原来的数据库与容器的数据卷彼此独立。

## 本机离线备份与恢复演练

先用 stop-local.cmd 停止写入，在项目根目录打开 PowerShell。每次选择新的备份目录名。

```powershell
Set-Location backend
.\.venv\Scripts\python.exe backup.py ..\backups\before-release
.\.venv\Scripts\python.exe backup.py ..\backups\rehearsal --restore ..\backups\before-release
```

备份包含 SQLite 数据库、uploads 图片和 SHA256SUMS。工具检查数据库完整性、外键和恢复前的校验值，拒绝写入已有目录。恢复命令只生成副本，当前系统不会切换数据库。请把备份加密保存在机器之外，勿上传到代码仓库或课程作业。密钥另行保管。自定义图片目录时，先确认 STYLEMATE_UPLOAD_DIR 指向实际目录。

## 服务器准备

1. 准备支持 Docker Compose v2 的主机和一个已配置 HTTPS 的反向代理。代理将同域全部请求转发到 http://127.0.0.1:18000，允许多张图片的请求体，并为 AI 请求预留足够时间。不要向公网开放 18000。
2. 在项目根目录新建仅部署者可读的 .env.production。使用下方命令生成随机值，写入 AUTH_SECRET_KEY 并长期保留。初次演练设 AI_MODE=off。按需再填写通义千问配置。不要复制本机网卡设置。
3. 首次启动创建空数据卷。升级前先停服务并备份。容器会自动执行数据库迁移。不要同时启动多个实例写入该卷。

```sh
python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose --env-file .env.production up -d --build --wait
curl -fsS http://127.0.0.1:18000/api/v1/ready
```

预期返回 ready。health 只检查进程，ready 还检查迁移版本、数据库表和图片目录写入。正式登录请使用 HTTPS 域名，HTTP 下浏览器可能不会发送登录凭据。生产环境关闭交互式接口文档。通过域名注册测试账号，添加衣物和图片，重启后验证登录与照片，再用另一个账号核对隔离。管理员仍由运维人员通过 python -m app.manage_admin 交互设置。

## 容器离线备份

在 Linux 宿主机项目根目录执行，使用新的备份目录名。临时容器复用停服后的数据卷。

```sh
mkdir -p backups
sudo chown 10001 backups
docker compose --env-file .env.production stop stylemate
docker compose --env-file .env.production run --rm --no-deps -v "$PWD/backups:/backup" stylemate python backup.py /backup/release-43
docker compose --env-file .env.production run --rm --no-deps -v "$PWD/backups:/backup" stylemate python backup.py /backup/check-43 --restore /backup/release-43
docker compose --env-file .env.production start stylemate
```

请勿运行 docker compose down -v 删除生产数据。回滚时先保留故障现场，再用匹配版本的代码和已验证的备份，在新卷中恢复 stylemate.db 和 uploads 并核对权限，验收后再切换流量。此流程不包含 PostgreSQL 迁移、公网证书或自动定时备份。

## alpha.45 上线前核查

- 反向代理需保留 Sec-Fetch-Site。浏览器明确标记为跨站的写入请求会被拒绝。应用端登录和注册请求体上限为 8 KiB，旧衣橱一次导入上限为 64 MiB，其他接口为 32 MiB，均按传输的请求体计。反向代理若设更低限制，大图或批量导入可能提前被拒绝。
- 新图片仍限制单张 1 MiB、1600 万像素，入库时尝试解码首帧。原数据库和历史图片不批量改写。
- 通过生产入口 app.site 提供前端静态资源。检查浏览器网络面板中 JS 和 CSS 的 gzip 压缩，确认接口响应带 no-store。生产页限制外部脚本和页面嵌入，新增第三方资源前需重新核对内容安全策略。
- 上线前在实际域名上复验 HTTPS 登录、图片权限、社区撤回、备份恢复和并发负载。若开放游客 AI，请先评估使用成本和滥用风险，本版未设置调用配额。

## alpha.46 每日自动备份

适用于 Ubuntu、项目目录 /opt/stylemate、Docker Compose 和 SQLite。线上运行 alpha.45 容器时也能安装，无需重建容器。用 root 在项目根目录执行以下命令。安装程序先启动一次备份，校验通过才启用定时器。

```sh
bash scripts/install-backup.sh
```

北京时间每天 04:00 在 /var/backups/stylemate 下生成压缩包，文件名用 UTC 时间。保留最近 7 份自动生成的成功备份。服务器离线期间错过的任务会在定时器恢复时补跑。打包前检查容器临时目录空间，快照期间短暂占用 SQLite 写锁，数据量大时写入可能等待或超时。备份只包含数据库、上传目录和校验文件，不包含 .env.production、证书或 SSH 密钥。

以下命令依次检查计划、最近执行日志和备份空间。若日志报错，排查后执行 systemctl start stylemate-backup.service 重试。

```sh
systemctl list-timers --all stylemate-backup.timer
journalctl -u stylemate-backup.service -n 20 --no-pager
du -sh /var/backups/stylemate
```

同机备份无法防止整盘损坏或服务器释放。定期将压缩包下载到受保护的异地存储，按敏感数据保管。恢复演练只使用自己的可信备份。先在空目录中解压，进入 snapshot 后运行 sha256sum -c SHA256SUMS。将 snapshot 作为上文 backup.py --restore 的来源，恢复到全新目录验证，避免覆盖正在使用的卷。停用计划可执行 systemctl disable --now stylemate-backup.timer，已有备份保留。
