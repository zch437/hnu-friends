-- ============================================
-- 海南大学校园交友平台 - 好友系统数据表
-- 安全版：只创建不存在的表，不会删除任何数据
-- ============================================

-- ============================================
-- 1. 好友申请表 (friend_requests)
-- ============================================
CREATE TABLE IF NOT EXISTS friend_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_student_id VARCHAR(20) NOT NULL,
    to_student_id VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (from_student_id) REFERENCES users(student_id),
    FOREIGN KEY (to_student_id) REFERENCES users(student_id)
);

-- 创建索引（如果不存在）
CREATE INDEX IF NOT EXISTS idx_friend_requests_from ON friend_requests(from_student_id);
CREATE INDEX IF NOT EXISTS idx_friend_requests_to ON friend_requests(to_student_id);
CREATE INDEX IF NOT EXISTS idx_friend_requests_status ON friend_requests(status);

-- ============================================
-- 2. 好友关系表 (friends)
-- ============================================
CREATE TABLE IF NOT EXISTS friends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_student_id VARCHAR(20) NOT NULL,
    friend_student_id VARCHAR(20) NOT NULL,
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_student_id) REFERENCES users(student_id),
    FOREIGN KEY (friend_student_id) REFERENCES users(student_id),
    UNIQUE(user_student_id, friend_student_id)
);

-- 创建索引（如果不存在）
CREATE INDEX IF NOT EXISTS idx_friends_user ON friends(user_student_id);
CREATE INDEX IF NOT EXISTS idx_friends_friend ON friends(friend_student_id);

-- ============================================
-- 说明：
-- - 此SQL只会创建不存在的表，不会删除已有数据
-- - 可以在 SQLite 命令行或任何SQLite客户端中执行
-- - 也可以在 Flask 应用启动时自动执行
-- ============================================
