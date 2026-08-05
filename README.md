# 🎓 海南大学校园交友平台 (HNU Friends)

基于 Flask 构建的校园社交平台，面向在校学生提供**智能交友匹配**、**好友申请**与**个人资料管理**服务。匹配算法结合年级与共同兴趣计算匹配度，帮助同学高效结识志同道合的朋友。

## ✨ 功能特性

- **用户认证** — 学号注册/登录/登出，Session 会话管理，密码经 Werkzeug 哈希存储
- **个人资料** — 学号、姓名、性别、学院、年级、联系方式（微信/QQ/手机）管理
- **头像上传** — 支持 jpg/jpeg/png/webp 格式，5MB 大小校验，BLOB 与文件双模式存储
- **爱好管理** — 每位用户可维护 5 个兴趣标签，作为匹配算法核心输入
- **智能匹配** — 基于"同年级 + 共同兴趣"的评分算法，≥80 分触发推荐
- **好友申请** — 发送/接收/同意/拒绝好友申请，未读消息红色角标提醒
- **好友管理** — 好友列表、好友详情查看、删除好友
- **消息通知页** — 集中展示收到的交友申请，支持快速处理

## 🛠 技术栈

| 层面 | 技术 |
|------|------|
| 后端框架 | Python Flask |
| ORM / 数据库 | SQLAlchemy + SQLite |
| 安全 | Werkzeug 密码哈希、Session 会话认证、文件扩展名/大小校验 |
| 跨域 | Flask-CORS |
| 前端 | 原生 HTML/CSS/JS + Fetch 异步请求 + Font Awesome 6 |
| 数据存储 | SQLite（`instance/hainanu.db`）、用户头像本地文件存储 |

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 依赖：`flask`、`flask-cors`、`flask-sqlalchemy`、`werkzeug`

```bash
# 1. 安装依赖
pip install flask flask-cors flask-sqlalchemy

# 2. （可选）设置会话密钥，不设置则使用代码内置默认值
# 生产环境强烈建议通过环境变量注入
export SECRET_KEY="你的随机密钥"   # Windows: set SECRET_KEY=你的随机密钥

# 3. 启动服务（首次启动自动创建数据库表）
python app.py
```

启动成功后访问：

- 登录/注册：http://127.0.0.1:5000/login
- 个人主页：http://127.0.0.1:5000/home
- 消息通知：http://127.0.0.1:5000/notifications

### 生成测试数据

```bash
# 批量生成 20 个测试用户（学号 20230010001 起，密码 123456）
python add_account.py

# 或使用 SQL 脚本手动初始化好友相关表
# 在 sqlite3 中执行 init_friend_tables.sql
```

## 📁 项目结构

```
HUN_self_build version1.2.1/
├── app.py                   # Flask 主应用（20+ RESTful API + 页面路由）
├── add_account.py           # 测试用户批量生成脚本
├── init_friend_tables.sql   # 好友相关表 SQL 初始化脚本
├── login_register.html      # 登录/注册页面
├── home.html                # 个人主页（匹配、资料、好友管理）
├── notifications.html       # 消息通知页（好友申请处理）
├── home_js_additions.js     # 前端通知/好友申请交互增强
├── INTEGRATION_GUIDE.md     # 集成说明文档
├── AVATAR_MIGRATION_GUIDE.md# 头像存储迁移说明
└── static/
    └── font-awesome/        # Font Awesome 6 图标库
```

## 🎯 匹配算法

```
匹配分 = 基础分 50
       + 同年级 +50            （模拟同校区，学号同年视为同届）
       + 共同兴趣 ×10          （每个相同兴趣 +10，上限 100 分）
```

- **匹配阈值**：总分 ≥ 80 分才推荐
- **避免重复**：已匹配/已跳过的用户进入内存排除列表（`match_exclude_cache`），下次匹配自动跳过
- 匹配后可通过"发送交友申请"建立好友关系

## 🔐 安全设计

- 密码使用 `werkzeug.security.generate_password_hash` 哈希存储，不保存明文
- 所有业务接口通过 `login_required` 装饰器校验登录态
- 头像上传校验扩展名白名单 + 5MB 大小限制
- `SECRET_KEY` 支持环境变量注入，避免密钥硬编码（默认值仅用于本地开发）

## 📄 许可证

MIT License

---

*项目构建：2025-2026 · 海南大学校园社交方向实践项目*
