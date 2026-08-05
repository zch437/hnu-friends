# 好友系统新增功能 - 集成指南

## 说明
本指南说明如何将消息通知和好友申请功能集成到现有项目中。

---

## 文件清单

| 文件名 | 说明 |
|--------|------|
| `init_friend_tables.sql` | 创建好友系统数据库表的SQL |
| `friend_api_additions.py` | 新增的后端API代码（追加到app.py） |
| `notifications.html` | 消息通知页面（全新独立页面） |
| `profile_menu_addition.html` | 个人中心新增消息入口的HTML代码 |
| `home_js_additions.js` | home.html需要新增的JavaScript代码 |

---

## 集成步骤

### 步骤1：创建数据库表

**方法A：使用SQL文件（推荐）**
```bash
# 在项目目录下执行
sqlite3 instance/hainanu.db < init_friend_tables.sql
```

**方法B：让Flask自动创建**
将 `friend_api_additions.py` 中的模型类代码追加到 `app.py` 后，
重启服务器时会自动创建表（因为模型类有 `__tablename__` 和 `db.Model`）。

---

### 步骤2：添加后端API代码

**操作**：将 `friend_api_additions.py` 中的全部代码追加到 `app.py` 文件末尾，
**在 `if __name__ == '__main__':` 之前**。

**位置示例**：
```python
# ============================================
# 启动
# ============================================

# <-- 在这里插入新增代码

if __name__ == '__main__':
    init_database()
    print("="*60)
    print("🚀 服务器启动成功！")
    # ... 后续代码
```

---

### 步骤3：添加消息通知页面

**操作**：将 `notifications.html` 文件直接复制到项目根目录（与 `home.html` 同级）。

**效果**：访问 `http://127.0.0.1:5000/notifications` 即可打开消息通知页面。

---

### 步骤4：修改个人中心页面

**操作**：将 `profile_menu_addition.html` 中的以下代码插入到 `home.html` 的"我的页面"中。

**具体位置**：
在 `home.html` 中搜索以下代码片段（约第1286行附近）：
```html
                <!-- 菜单列表 -->
                <div class="menu-section">
                    <div class="menu-item" onclick="switchPage('edit-profile')">
```

**在之前或之后插入**：
```html
        <!-- 消息通知菜单项（带小红点） -->
        <div class="menu-section">
            <div class="menu-item" onclick="goToNotifications()">
                <div class="menu-icon orange">
                    <i class="fas fa-bell"></i>
                </div>
                <span class="menu-text">消息通知</span>
                <span class="notification-badge" id="notificationBadge" style="display: none;">0</span>
                <i class="fas fa-chevron-right menu-arrow"></i>
            </div>
        </div>
```

---

### 步骤5：添加CSS样式

**操作**：将以下CSS添加到 `home.html` 的 `<style>` 标签内（任何位置均可）：

```css
/* 消息小红点样式 */
.notification-badge {
    background: linear-gradient(135deg, #f56565 0%, #e53e3e 100%);
    color: white;
    font-size: 11px;
    font-weight: 600;
    min-width: 20px;
    height: 20px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 0 6px;
    margin-right: 8px;
    animation: pulse-badge 2s ease-in-out infinite;
}

@keyframes pulse-badge {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.1); }
}
```

---

### 步骤6：添加JavaScript代码

**操作**：将 `home_js_additions.js` 中的代码追加到 `home.html` 的 `<script>` 标签末尾。

**注意**：需要合并/修改以下几处：

#### 6.1 修改 `sendFriendRequest` 函数
找到原有的 `sendFriendRequest` 函数，**整个替换**为 `home_js_additions.js` 中的新版本。

#### 6.2 修改 `DOMContentLoaded` 事件
找到原有的：
```javascript
document.addEventListener('DOMContentLoaded', async function() {
    // 检查登录状态
    const isLoggedIn = await checkLogin();
    if (isLoggedIn) {
        // 加载首页数据
        loadProfile();
    }
    // 加载用户人数（无需登录）
    loadUserCount();
});
```

**替换为**：
```javascript
document.addEventListener('DOMContentLoaded', async function() {
    // 检查登录状态
    const isLoggedIn = await checkLogin();
    if (isLoggedIn) {
        // 加载首页数据
        loadProfile();
        // 新增：加载未读消息数量
        loadUnreadCount();
        // 新增：加载好友列表
        loadFriendsList();
    }
    // 加载用户人数（无需登录）
    loadUserCount();
});
```

#### 6.3 修改 `switchPage` 函数
找到 `switchPage` 函数的页面特定初始化部分，添加新逻辑：

```javascript
    // 页面特定初始化
    if (pageName === 'profile') {
        loadProfile();
        loadUnreadCount();  // 新增：刷新未读数量
    } else if (pageName === 'friends') {
        loadFriendsList();  // 新增：加载好友列表
    } else if (pageName === 'edit-profile') {
        loadProfileForEdit();
    } else if (pageName === 'edit-interests') {
        loadHobbies();
    }
```

#### 6.4 添加新函数
将 `home_js_additions.js` 中的以下函数直接追加到 `<script>` 标签末尾：
- `goToNotifications()`
- `loadUnreadCount()`
- `loadFriendsList()`
- `renderFriendsList(friends)`
- `viewFriendDetail(studentId)`
- `showFriendDetailModal(friend)`
- `closeFriendDetailModal()`

---

## 新增接口列表

| 接口路径 | 方法 | 说明 |
|----------|------|------|
| `/api/friend_request/send` | POST | 发送好友申请 |
| `/api/friend_request/received` | GET | 获取收到的好友申请列表 |
| `/api/friend_request/unread_count` | GET | 获取未读申请数量 |
| `/api/friend_request/accept` | POST | 同意好友申请 |
| `/api/friend_request/reject` | POST | 拒绝好友申请 |
| `/api/friends/list` | GET | 获取好友列表 |
| `/api/friends/detail/<student_id>` | GET | 获取好友详情 |

---

## 新增数据库表

### friend_requests 表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| from_student_id | VARCHAR(20) | 发送者学号 |
| to_student_id | VARCHAR(20) | 接收者学号 |
| status | VARCHAR(20) | 状态：pending/accepted/rejected |
| create_time | DATETIME | 创建时间 |
| update_time | DATETIME | 更新时间 |

### friends 表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| user_student_id | VARCHAR(20) | 用户学号 |
| friend_student_id | VARCHAR(20) | 好友学号 |
| create_time | DATETIME | 创建时间 |

---

## 功能验证清单

- [ ] 登录后个人中心显示消息通知入口
- [ ] 收到好友申请后小红点显示数量
- [ ] 点击消息通知跳转到新页面
- [ ] 消息通知页面显示好友申请卡片
- [ ] 申请卡片显示对方头像、昵称、年级、专业、签名/兴趣
- [ ] 点击同意按钮后双方成为好友
- [ ] 点击拒绝按钮后申请从列表移除
- [ ] 好友列表页面显示已添加的好友
- [ ] 点击好友卡片可查看详情（含联系方式）
- [ ] 匹配页面点击"交友"真正发送好友申请

---

## 注意事项

1. **原有功能不受影响**：所有新增代码都是独立的，不会修改或删除原有逻辑。

2. **数据库安全**：SQL使用 `CREATE TABLE IF NOT EXISTS`，不会删除已有数据。

3. **样式统一**：所有新增UI元素都使用与现有页面一致的CSS变量和设计风格。

4. **路由跳转**：沿用项目现有的页面跳转方式（`window.location.href`）。

5. **Session保持**：好友申请接口使用与原有接口相同的session验证机制。

---

## 故障排查

**问题1：数据库表未创建**
- 解决：手动执行SQL文件，或重启Flask服务

**问题2：消息通知页面404**
- 解决：确保 `notifications.html` 与 `app.py` 在同一目录

**问题3：小红点不显示**
- 解决：检查 `loadUnreadCount()` 是否在 `DOMContentLoaded` 中被调用

**问题4：发送好友申请失败**
- 解决：检查 `app.py` 中是否已追加API代码，以及数据库表是否存在
