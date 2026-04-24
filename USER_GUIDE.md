# DNS Manager 用户使用手册

基于 BIND9 的 DNS 管理服务，提供 REST API 管理多 View 隔离的 DNS 记录。

## 目录

- [1. 系统架构](#1-系统架构)
- [2. 环境要求](#2-环境要求)
- [3. 部署](#3-部署)
- [4. API 参考](#4-api-参考)
- [5. 多 View 隔离](#5-多-view-隔离)
- [6. 运维操作](#6-运维操作)
- [7. 升级与迁移](#7-升级与迁移)
- [8. 故障排查](#8-故障排查)

---

## 1. 系统架构

```
客户端 → REST API (:8080) → SQLite → ConfigManager → 生成 named.conf + zone file
                                  ↓
                            rndc 控制通道 (:953)
                                  ↓
                        BIND9 named (:53) → 响应 DNS 查询
```

- **dns-manager**：Python/FastAPI 服务，管理配置元数据并生成 BIND9 配置文件
- **BIND9 named**：实际 DNS 服务器，处理 UDP/TCP 53 端口的 DNS 查询
- **SQLite**：存储 views、zones、records、SOA 参数的配置数据库

Docker 部署时两者运行在独立容器中，通过共享卷和 rndc 网络通信协作。

---

## 2. 环境要求

### Docker 部署（推荐）

- Docker 20.10+
- Docker Compose v2+

### 裸机部署

- Python 3.10+
- BIND9 9.20+
- 操作系统：Linux（Debian/Ubuntu/CentOS/RHEL）或 macOS
- Root 权限（BIND9 安装和配置需要）

---

## 3. 部署

### 3.1 Docker 部署（推荐）

```bash
cd dns-manager

# 一键启动（自动生成 RNDC key、构建镜像、启动服务）
./scripts/docker-setup.sh
```

启动后：
- API 端点：`http://localhost:8080`
- DNS 服务：`localhost:53`
- 健康检查：`curl http://localhost:8080/health`

**手动步骤（如果不想用脚本）：**

```bash
# 1. 创建数据目录
mkdir -p data/bind-config data/bind-zones data/dns-manager

# 2. 生成 RNDC key
openssl rand -base64 32 > /tmp/rndc_secret
cat > data/bind-config/rndc.key <<EOF
key "rndc-key" {
    algorithm hmac-sha256;
    secret "$(cat /tmp/rndc_secret)";
};
EOF

# 3. 复制初始 BIND9 配置
cp configs/bind/named.conf data/bind-config/
cp configs/bind/rndc.conf data/bind-config/

# 4. 启动
docker compose up -d
```

**停止服务：**

```bash
docker compose down
```

**数据持久化：** 所有数据（SQLite 数据库、生成的 BIND9 配置、zone 文件）存储在 `data/` 目录下，容器重启不会丢失。

### 3.2 裸机部署

```bash
# 1. 安装 BIND9
sudo ./scripts/setup-bind.sh

# 2. 安装 Python 依赖
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 3. 配置环境变量（或创建 .env 文件）
cp .env.example .env
# 编辑 .env 文件，确保 BIND9 路径正确

# 4. 启动服务
uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8080
```

### 3.3 配置参考

所有环境变量见下表：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `HTTP_HOST` | `0.0.0.0` | API 监听地址 |
| `HTTP_PORT` | `8080` | API 监听端口 |
| `CORS_ORIGINS` | `*` | CORS 允许的域名，逗号分隔 |
| `DB_PATH` | `./data/dns-manager.db` | SQLite 数据库路径 |
| `BIND9_CONFIG_PATH` | `/etc/named/named.conf` | named.conf 路径 |
| `BIND9_ZONE_DIR` | `/etc/named/zones` | Zone 文件目录 |
| `BIND9_RNDC_PATH` | `/usr/sbin/rndc` | rndc 二进制路径 |
| `BIND9_RNDC_CONFIG` | `/etc/named/rndc.conf` | rndc.conf 路径 |
| `BIND9_RNDC_SERVER` | (空) | rndc 连接的目标主机（Docker 中设为 `bind9`） |
| `BIND9_NAMED_CHECKCONF` | `/usr/sbin/named-checkconf` | 配置校验工具路径 |
| `BIND9_NAMED_CHECKZONE` | `/usr/sbin/named-checkzone` | Zone 校验工具路径 |
| `LOG_LEVEL` | `info` | 日志级别：debug, info, warn, error |
| `LOG_FORMAT` | `json` | 日志格式：json, text |
| `AUTH_ENABLED` | `false` | 是否启用 API 认证 |
| `AUTH_ADMIN_KEY` | | 管理员 API 密钥（读写权限） |
| `AUTH_READ_KEY` | | 只读 API 密钥（仅 GET 请求） |

---

## 4. API 参考

所有 API 端点基础路径：`http://localhost:8080/api/v1`

### 4.1 认证

当 `AUTH_ENABLED=true` 时，所有 API 请求需要携带令牌：

```bash
# 管理员（读写）—— 在 Authorization header 中传递
curl -H "Authorization: Bearer ${AUTH_ADMIN_KEY}" http://localhost:8080/api/v1/views

# 只读用户（仅 GET）—— 同样在 Authorization header 中传递
curl -H "Authorization: Bearer ${AUTH_READ_KEY}" http://localhost:8080/api/v1/views
```

### 4.2 Views（视图）

Views 是 BIND9 多 View 隔离的核心。每个 View 根据客户端 IP 返回不同的 DNS 解析结果。

**创建 View：**

```bash
curl -X POST http://localhost:8080/api/v1/views \
  -H "Content-Type: application/json" \
  -d '{
    "name": "internal",
    "match_clients": "10.0.0.0/8;192.168.0.0/16",
    "recursion": true,
    "allow_transfer": "none"
  }'
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `name` | string | 是 | View 名称，1-63 字符，仅允许字母/数字/下划线/连字符 |
| `match_clients` | string | 是 | 匹配的客户端 IP 或网络，分号分隔。支持 `any`、`none`、`localhost`、`10.0.0.0/8` 格式 |
| `recursion` | bool | 否 | 是否允许递归查询，默认 false |
| `allow_transfer` | string | 否 | 允许区域传输的 ACL，默认 "none" |

响应示例：

```json
{
  "id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "name": "internal",
  "match_clients": "10.0.0.0/8;192.168.0.0/16",
  "recursion": true,
  "allow_transfer": "none",
  "created_at": "2026-04-24 15:30:00",
  "updated_at": "2026-04-24 15:30:00"
}
```

**列出所有 Views：**

```bash
curl http://localhost:8080/api/v1/views
curl "http://localhost:8080/api/v1/views?limit=10&offset=0"
```

**获取单个 View：**

```bash
curl http://localhost:8080/api/v1/views/{view_id}
```

**更新 View：**

```bash
curl -X PUT http://localhost:8080/api/v1/views/{view_id} \
  -H "Content-Type: application/json" \
  -d '{"name": "new-name", "match_clients": "172.16.0.0/12"}'
```

所有字段均为可选，只更新提供的字段。

**删除 View：**

```bash
curl -X DELETE http://localhost:8080/api/v1/views/{view_id}
```

> ⚠️ 删除 View 会级联删除其下所有 Zones 和 Records。

### 4.3 Zones（区域）

**创建 Zone：**

```bash
curl -X POST http://localhost:8080/api/v1/views/{view_id}/zones \
  -H "Content-Type: application/json" \
  -d '{
    "name": "example.com",
    "type": "master",
    "allow_update": "none",
    "soa_params": {
      "primary_ns": "ns1.example.com",
      "admin_email": "admin@example.com",
      "serial": 2025010101,
      "refresh": 3600,
      "retry": 900,
      "expire": 604800,
      "minimum_ttl": 86400
    }
  }'
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `name` | string | 是 | Zone 名称，如 `example.com` |
| `type` | string | 否 | Zone 类型：`master`、`slave`、`hint`、`forward`，默认 `master` |
| `allow_update` | string | 否 | 允许动态更新的 ACL，默认 "none" |
| `soa_params` | object | 否 | SOA 参数，仅 master 类型 zone 需要 |

`soa_params` 子字段：

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `primary_ns` | string | `"ns1."` | 主 DNS 服务器 |
| `admin_email` | string | `"admin."` | 管理员邮箱 |
| `serial` | int | `1` | SOA 序列号（自动递增） |
| `refresh` | int | `3600` | 刷新间隔（秒） |
| `retry` | int | `900` | 重试间隔（秒） |
| `expire` | int | `604800` | 过期时间（秒） |
| `minimum_ttl` | int | `86400` | 最小 TTL（秒） |

**列出 Zones：**

```bash
curl http://localhost:8080/api/v1/views/{view_id}/zones
curl "http://localhost:8080/api/v1/views/{view_id}/zones?limit=20&offset=0"
```

**获取 Zone：**

```bash
curl http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}
```

**更新 Zone：**

```bash
curl -X PUT http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id} \
  -H "Content-Type: application/json" \
  -d '{"name": "new-name.com"}'
```

**删除 Zone：**

```bash
curl -X DELETE http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}
```

> ⚠️ 删除 Zone 会级联删除其下所有 Records。

### 4.4 SOA 参数

**获取 SOA：**

```bash
curl http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/soa
```

响应示例：

```json
{
  "zone_id": "...",
  "primary_ns": "ns1.example.com.",
  "admin_email": "admin@example.com.",
  "serial": 2026042401,
  "refresh": 3600,
  "retry": 900,
  "expire": 604800,
  "minimum_ttl": 86400
}
```

**更新 SOA：**

```bash
curl -X PUT http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/soa \
  -H "Content-Type: application/json" \
  -d '{
    "refresh": 7200,
    "minimum_ttl": 43200
  }'
```

修改 SOA 后 serial 自动递增，zone 自动 reload。

### 4.5 Records（记录）

#### A 记录（IPv4 地址映射）

**创建：**

```bash
curl -X POST http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records \
  -H "Content-Type: application/json" \
  -d '{
    "name": "www",
    "type": "A",
    "ttl": 300,
    "target": "192.168.1.10"
  }'
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `name` | string | 是 | 记录名。`@` 表示 zone 本身，`www` 表示 `www.example.com` |
| `type` | string | 是 | 记录类型：`A`, `AAAA`, `CNAME`, `MX`, `TXT`, `NS`, `SRV`, `PTR` |
| `ttl` | int | 否 | TTL（秒），默认 3600 |
| `target` | string | 是 | 记录目标值。A 记录必须为合法 IPv4 地址 |
| `priority` | int | 否 | MX/SRV 记录的优先级 |
| `weight` | int | 否 | SRV 记录的权重 |
| `port` | int | 否 | SRV Records的端口 |

#### CNAME Record（别名）

```bash
curl -X POST http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records \
  -H "Content-Type: application/json" \
  -d '{
    "name": "cdn",
    "type": "CNAME",
    "ttl": 3600,
    "target": "origin.example.com."
  }'
```

> ⚠️ CNAME Record 的 `target` 必须是一个合法的域名，建议以 `.` 结尾表示 FQDN。

#### 完整示例：搭建一个内网 DNS

```bash
BASE="http://localhost:8080/api/v1"

# 1. 创建内网 View
VIEW=$(curl -s -X POST $BASE/views \
  -H "Content-Type: application/json" \
  -d '{"name":"internal","match_clients":"10.0.0.0/8;172.16.0.0/12","recursion":true}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

echo "View ID: $VIEW"

# 2. 创建 dev.local Zone
ZONE=$(curl -s -X POST $BASE/views/$VIEW/zones \
  -H "Content-Type: application/json" \
  -d '{"name":"dev.local","soa_params":{"primary_ns":"ns1.dev.local","admin_email":"ops@dev.local"}}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

echo "Zone ID: $ZONE"

# 3. 添加 A Record
curl -s -X POST $BASE/views/$VIEW/zones/$ZONE/records \
  -H "Content-Type: application/json" \
  -d '{"name":"@"," type":"A","ttl":600,"target":"10.0.0.1"}'

curl -s -X POST $BASE/views/$VIEW/zones/$ZONE/records \
  -H "Content-Type: application/json" \
  -d '{"name":"api","type":"A","ttl":300,"target":"10.0.0.10"}'

curl -s -X POST $BASE/views/$VIEW/zones/$ZONE/records \
  -H "Content-Type: application/json" \
  -d '{"name":"db","type":"A","ttl":300,"target":"10.0.0.20"}'

# 4. 添加 CNAME Record
curl -s -X POST $BASE/views/$VIEW/zones/$ZONE/records \
  -H "Content-Type: application/json" \
  -d '{"name":"www","type":"CNAME","ttl":3600,"target":"api.dev.local."}'
```

**查询 Records：**

```bash
# 列出所有 Records
curl http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records

# 按类型过滤
curl "http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records?type=A"
curl "http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records?type=CNAME"

# 分页
curl "http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records?limit=50&offset=0"
```

**获取单个 Record：**

```bash
curl http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records/{record_id}
```

**更新 Record：**

```bash
curl -X PUT http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records/{record_id} \
  -H "Content-Type: application/json" \
  -d '{
    "target": "10.0.0.11",
    "ttl": 600
  }'
```

**删除 Record：**

```bash
curl -X DELETE http://localhost:8080/api/v1/views/{view_id}/zones/{zone_id}/records/{record_id}
```

### 4.6 管理端点

**强制重载 BIND9 配置：**

```bash
curl -X POST http://localhost:8080/api/v1/admin/reload
```

**查看 BIND9 状态：**

```bash
curl http://localhost:8080/api/v1/admin/status
```

**健康检查：**

```bash
curl http://localhost:8080/health
```

响应示例：

```json
{
  "status": "ok",
  "time": "2026-04-24T15:30:00Z",
  "bind9": "running",
  "db": "connected"
}
```

### 4.7 状态码说明

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 201 | 创建成功 |
| 204 | 删除成功（无返回内容） |
| 400 | 请求参数错误（校验失败） |
| 401 | 缺少认证令牌 |
| 403 | 令牌无效或权限不足 |
| 404 | 资源不存在 |
| 409 | 资源冲突（如重名） |
| 500 | 服务器内部错误 |

---

## 5. 多 View 隔离

多 View 是 BIND9 的核心功能之一。通过 View 隔离，你可以根据客户端 IP 返回不同的 DNS 解析。

### 5.1 典型场景

**内网 vs 外网：**

```bash
# 外网 View —— 面向公网
curl -X POST http://localhost:8080/api/v1/views \
  -H "Content-Type: application/json" \
  -d '{
    "name": "external",
    "match_clients": "any",
    "recursion": false
  }'

# 内网 View —— 面向企业内网
curl -X POST http://localhost:8080/api/v1/views \
  -H "Content-Type: application/json" \
  -d '{
    "name": "internal",
    "match_clients": "10.0.0.0/8;192.168.0.0/16;172.16.0.0/12",
    "recursion": true
  }'
```

**不同业务线隔离：**

```bash
curl -X POST http://localhost:8080/api/v1/views \
  -H "Content-Type: application/json" \
  -d '{"name": "prod", "match_clients": "10.1.0.0/16"}'

curl -X POST http://localhost:8080/api/v1/views \
  -H "Content-Type: application/json" \
  -d '{"name": "staging", "match_clients": "10.2.0.0/16"}'

curl -X POST http://localhost:8080/api/v1/views \
  -H "Content-Type: application/json" \
  -d '{"name": "dev", "match_clients": "10.3.0.0/16"}'
```

### 5.2 View 匹配规则

BIND9 从上到下匹配 View，使用第一个 `match_clients` 命中的 View：

```
external  → match_clients: any              # 匹配所有（兜底）
internal  → match_clients: 10.0.0.0/8       # 匹配内网 IP
```

对于同一个域名 `example.com`，内网用户可能得到内网 IP，而外网用户得到公网 IP——只需分别在两个 View 中创建同名 Zone、添加不同的 Record。

### 5.3 View 规则优先级注意事项

- API 中 View 的创建顺序决定了 BIND9 中的匹配顺序：先创建的 View 优先匹配
- 如需调整顺序，删除并按需要的顺序重新创建 View
- 建议将最具体的匹配条件（如特定子网）的 View 先创建，通用匹配（如 `any`）最后创建

---

## 6. 运维操作

### 6.1 查看日志

```bash
# Docker 部署
docker logs -f dns-api        # API 服务日志
docker logs -f dns-bind9      # BIND9 日志

# 裸机部署 —— 日志输出到 stdout
```

日志格式示例（JSON）：

```json
{"time":"2026-04-24T15:30:00,123","level":"INFO","logger":"dns-manager","message":"POST /api/v1/views 201 15ms"}
```

### 6.2 备份与恢复

**备份：**

```bash
# 备份 SQLite 数据库（包含所有配置元数据）
cp data/dns-manager/dns-manager.db backups/db-$(date +%Y%m%d).db

# 备份生成的 BIND9 配置
cp -r data/bind-config backups/bind-config-$(date +%Y%m%d)
cp -r data/bind-zones backups/bind-zones-$(date +%Y%m%d)
```

**恢复：**

```bash
# 停止服务
docker compose down

# 恢复数据库
cp backups/db-20260424.db data/dns-manager/dns-manager.db

# 恢复配置
cp -r backups/bind-config-20260424/* data/bind-config/
cp -r backups/bind-zones-20260424/* data/bind-zones/

# 重启服务
docker compose up -d
```

### 6.3 验证 DNS 解析

部署完成后，使用 `dig` 或 `nslookup` 验证 DNS 解析是否正确：

```bash
# 查询 A 记录
dig @localhost www.example.com

# 查询 CNAME 记录
dig @localhost cdn.example.com CNAME

# 模拟内网查询（需要指定源 IP 或从匹配的网段发起请求）
dig @localhost -b 10.0.0.100 www.example.com

# 查询 SOA 记录
dig @localhost example.com SOA
```

### 6.4 监控指标

可通过以下端点监控服务状态：

```bash
# 健康检查
curl http://localhost:8080/health

# BIND9 状态（包括运行时间、查询统计等）
curl http://localhost:8080/api/v1/admin/status
```

BIND9 统计信息 channel 默认监听在 TCP 8053 端口（如果 `enable_statistics_channel` 开启）：

```bash
# 查看 BIND9 统计
curl http://localhost:8053/
```

---

## 7. 升级与迁移

### 7.1 版本升级（Docker）

```bash
# 1. 备份现有数据
cp -r data/ backups/pre-upgrade-$(date +%Y%m%d-%H%M%S)

# 2. 拉取最新代码
cd dns-manager
git pull   # 如果使用 git

# 3. 停止旧服务
docker compose down

# 4. 重建镜像并启动
docker compose build --no-cache
docker compose up -d

# 5. 验证
curl http://localhost:8080/health
dig @localhost example.com SOA
```

### 7.2 BIND9 版本升级

更新 `docker-compose.yml` 中的 BIND9 镜像版本：

```yaml
services:
  bind9:
    image: internetsystemsconsortium/bind9:9.20  # 改为新版本
```

然后：

```bash
docker compose down
docker compose pull bind9
docker compose up -d
```

> ⚠️ BIND9 版本升级前建议在测试环境验证 zone file 和 named.conf 兼容性。

### 7.3 裸机 → Docker 迁移

```bash
# 1. 在裸机上导出数据库
cp /path/to/dns-manager.db ./data/dns-manager/

# 2. 复制 zone 文件
cp -r /etc/named/zones/* ./data/bind-zones/

# 3. 复制 BIND9 配置
cp /etc/named/named.conf ./data/bind-config/
cp /etc/named/rndc.conf ./data/bind-config/
cp /etc/named/rndc.key ./data/bind-config/

# 4. 调整 rndc.conf 中的 server 地址
# 将 default-server 127.0.0.1 改为 default-server bind9

# 5. 启动 Docker 环境
./scripts/docker-setup.sh
```

### 7.4 多环境迁移（开发 → 测试 → 生产）

推荐方式：直接迁移 SQLite 数据库文件。

```bash
# 从源环境导出（含 API 调用产生的所有配置）
scp user@dev-host:/path/to/data/dns-manager/dns-manager.db ./migration/

# 迁移到目标环境
scp ./migration/dns-manager.db user@prod-host:/path/to/data/dns-manager/

# 在目标环境触发配置重载
curl -X POST http://prod-api:8080/api/v1/admin/reload
```

> ⚠️ 注意不同环境路径差异。如果在目标环境 zone 目录路径不同，需要先更新数据库中的 `file_path` 字段。

---

## 8. 故障排查

### 8.1 API 无法访问

```bash
# 检查容器状态
docker compose ps

# 查看 API 容器日志
docker logs dns-api

# 检查端口
netstat -an | grep 8080
```

### 8.2 DNS 查询无响应

```bash
# 检查 BIND9 容器
docker logs dns-bind9

# 检查 BIND9 配置是否有效
docker exec dns-bind9 named-checkconf /etc/bind/named.conf

# 检查 zone 文件
docker exec dns-bind9 named-checkzone example.com /var/cache/bind/zones/internal/example.com.zone
```

### 8.3 API 更新后 DNS 解析未生效

```bash
# 手动触发生效
curl -X POST http://localhost:8080/api/v1/admin/reload

# 检查 BIND9 状态
curl http://localhost:8080/api/v1/admin/status

# 刷新 BIND9 缓存
docker exec dns-bind9 rndc flush
```

### 8.4 View 匹配不符合预期

1. 确认 View 创建顺序正确（先创建的在 named.conf 中排在前面）
2. 确认 `match_clients` 语法正确：`10.0.0.0/8;192.168.0.0/16`（分号分隔）
3. 用 `dig -b <source_ip>` 模拟特定 IP 测试匹配结果

### 8.5 常见错误码

| 错误 | 原因 | 解决 |
|------|------|------|
| `409` 创建 View/Zone 时 | 名称已存在 | 使用不同的 `name` |
| `404` 操作 Zone/Record 时 | Zone 不存在或已被删除 | 先确认资源 ID |
| `400` 创建 Record 时 | 校验失败 | 检查 type 是否合法、target 格式是否正确 |
| `400` 创建 A 记录时 | target 不是合法 IPv4 | 使用 `192.168.1.1` 格式 |
| `401` 无认证 | auth_enabled 但未传 token | 添加 `Authorization: Bearer <key>` header |
| `403` 无权限 | 使用 reader key 做写操作 | 改用 admin key |
