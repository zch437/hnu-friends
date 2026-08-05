# 头像存储改造迁移指南

## 概述

本次改造将头像从文件系统存储（`uploads/avatars/`）迁移到 SQLite 数据库 BLOB 存储。

## 主要变更

### 1. 数据库模型变更

**修改前：**
```python
avatar = db.Column(db.String(255), default='')  # 存储文件名
```

**修改后：**
```python
avatar = db.Column(db.LargeBinary, nullable=True)        # 存储图片二进制数据
avatar_type = db.Column(db.String(20), default='')       # 图片 MIME 类型
```

### 2. API 响应格式变更

**用户资料接口 (`/api/get_profile`)：**
- 移除：`avatar` (String，文件名)
- 新增：`has_avatar` (Boolean，是否有头像)
- 保留：`id` (Integer，用户ID，用于获取头像)

**好友列表接口 (`/api/friends/list`)：**
- 移除：`avatar` (String)
- 新增：`user_id` (Integer)、`has_avatar` (Boolean)

**好友详情接口 (`/api/friends/detail/<id>`)：**
- 移除：`avatar` (String)
- 新增：`user_id` (Integer)、`has_avatar` (Boolean)

**匹配接口 (`/api/match`)：**
- 移除：`avatar` (String)
- 新增：`user_id` (Integer)、`has_avatar` (Boolean)

**好友申请列表接口 (`/api/friend_request/received`)：**
- sender 对象中移除：`avatar` (String)
- sender 对象中新增：`user_id` (Integer)、`has_avatar` (Boolean)

### 3. 新增路由

| 路由 | 方法 | 说明 |
|------|------|------|
| `/get_avatar/<int:user_id>` | GET | 根据用户ID获取头像图片 |
| `/get_avatar_by_student_id/<student_id>` | GET | 根据学号获取头像图片 |

### 4. 前端引用变更

**修改前：**
```html
<img src="/uploads/avatars/${filename}" alt="头像">
```

**修改后：**
```html
<img src="/get_avatar/${user_id}" alt="头像">
```

## 数据库迁移步骤

### 方案一：直接删除重建（推荐，如果数据可丢弃）

1. 停止 Flask 服务
2. 删除旧数据库文件：`instance/hainanu.db`
3. 删除上传目录（可选，作为备份保留）：`uploads/avatars/`
4. 启动 Flask 服务，会自动创建新表结构
5. 重新注册用户

### 方案二：保留数据迁移（如果已有重要数据）

1. 备份数据库：
   ```bash
   cp instance/hainanu.db instance/hainanu.db.backup
   ```

2. 使用 SQLite 命令行或 DB 浏览器执行迁移脚本：

   ```sql
   -- 1. 添加新列
   ALTER TABLE users ADD COLUMN avatar_blob BLOB;
   ALTER TABLE users ADD COLUMN avatar_type VARCHAR(20) DEFAULT '';

   -- 2. 将旧头像文件读取为 BLOB 并存入新列（需要外部脚本辅助）
   -- 注意：SQLite 本身不支持直接读取文件为 BLOB，需要使用 Python 脚本

   -- 3. 删除旧列（SQLite 有限制，建议直接重建表）
   ```

3. Python 迁移脚本示例：

   ```python
   import sqlite3
   import os

   def migrate_avatars():
       db_path = 'instance/hainanu.db'
       upload_folder = 'uploads/avatars'

       conn = sqlite3.connect(db_path)
       cursor = conn.cursor()

       # 添加新列
       cursor.execute("ALTER TABLE users ADD COLUMN avatar_blob BLOB")
       cursor.execute("ALTER TABLE users ADD COLUMN avatar_type VARCHAR(20) DEFAULT ''")

       # 获取所有有头像的用户
       cursor.execute("SELECT id, avatar FROM users WHERE avatar != ''")
       users = cursor.fetchall()

       for user_id, filename in users:
           file_path = os.path.join(upload_folder, filename)
           if os.path.exists(file_path):
               # 读取文件为二进制
               with open(file_path, 'rb') as f:
                   blob_data = f.read()

               # 获取文件类型
               ext = filename.split('.')[-1].lower()
               mime_type = {
                   'jpg': 'image/jpeg',
                   'jpeg': 'image/jpeg',
                   'png': 'image/png',
                   'webp': 'image/webp'
               }.get(ext, 'image/png')

               # 更新数据库
               cursor.execute(
                   "UPDATE users SET avatar_blob = ?, avatar_type = ? WHERE id = ?",
                   (blob_data, mime_type, user_id)
               )
               print(f"迁移完成: 用户 {user_id}")

       conn.commit()
       conn.close()
       print("迁移完成！")

   if __name__ == '__main__':
       migrate_avatars()
   ```

## 兼容性说明

1. **旧文件兼容**：保留了 `/uploads/avatars/<filename>` 路由，但标记为弃用。如果旧文件存在，仍可访问。

2. **混合模式**：改造期间，新旧两种头像可以共存，但新上传的头像将存入数据库。

## 测试检查清单

- [ ] 新用户注册后上传头像
- [ ] 已登录用户修改头像
- [ ] 首页个人资料显示头像
- [ ] 好友列表显示好友头像
- [ ] 好友详情弹窗显示头像
- [ ] 匹配结果卡片显示头像
- [ ] 消息通知页面显示申请者头像
- [ ] 头像文件格式验证（仅允许 jpg/jpeg/png/webp）
- [ ] 头像文件大小验证（限制 2MB）
- [ ] 错误处理（上传非图片文件时的提示）

## 性能优化建议

1. **缓存**：新路由 `/get_avatar/<user_id>` 已添加 `Cache-Control: public, max-age=86400` 响应头，浏览器会缓存头像1天。

2. **缓存刷新**：在头像上传成功后，新头像 URL 添加时间戳参数 `?t=${Date.now()}` 强制刷新。

3. **数据库索引**：如果用户量很大，考虑为用户表的 id 字段建立索引（SQLite 默认主键已有索引）。

## 回滚方案

如果需要回滚到文件存储：

1. 恢复备份的数据库文件
2. 恢复上传目录中的文件
3. 回滚代码到改造前的版本

## 注意事项

1. 数据库存储 BLOB 会增加数据库文件大小，但简化了备份和部署流程
2. 单个 SQLite 数据库文件建议控制在几百 MB 以内，如果头像数量巨大（数万张），建议考虑使用专门的文件存储服务
3. 定期备份数据库文件，因为头像数据现在都在数据库中
