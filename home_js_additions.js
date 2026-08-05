
// ============================================
// home.html 需要新增的 JavaScript 代码
// 说明：将以下代码追加到 home.html 的 <script> 标签末尾
// ============================================

// ============================================
// 消息通知相关函数
// ============================================

/**
 * 跳转到消息通知页面
 */
function goToNotifications() {
    window.location.href = '/notifications';
}

/**
 * 获取未读好友申请数量
 */
async function loadUnreadCount() {
    try {
        const response = await fetch(`${API_BASE}/friend_request/unread_count`, {
            credentials: 'include'
        });
        const result = await response.json();

        if (result.code === 200 && result.data.count > 0) {
            const badge = document.getElementById('notificationBadge');
            if (badge) {
                badge.textContent = result.data.count > 99 ? '99+' : result.data.count;
                badge.style.display = 'flex';
            }
        }
    } catch (error) {
        console.error('获取未读数量失败:', error);
    }
}

// ============================================
// 好友申请相关函数（修改版）
// ============================================

/**
 * 发送好友请求 - 修改版（真正的后端发送）
 * 将此函数替换原有 sendFriendRequest 函数
 */
async function sendFriendRequest() {
    if (!currentMatchUser) {
        alert('匹配信息已过期，请重新匹配');
        return;
    }

    const btn = document.getElementById('addFriendBtn');
    const originalText = btn.innerHTML;

    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 发送中...';

    try {
        const response = await fetch(`${API_BASE}/friend_request/send`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            credentials: 'include',
            body: JSON.stringify({
                to_student_id: currentMatchUser.student_id
            })
        });

        const result = await response.json();

        if (result.code === 200) {
            btn.innerHTML = '<i class="fas fa-check"></i> 已发送';
            setTimeout(() => {
                alert(`已向 ${currentMatchUser.display_name} 发送交友申请！`);
                btn.innerHTML = '<i class="fas fa-check"></i> 已申请';
            }, 200);
        } else if (result.code === 409) {
            // 已经发送过或已是好友
            btn.innerHTML = '<i class="fas fa-check"></i> 已发送';
            alert(result.msg);
        } else {
            btn.innerHTML = originalText;
            btn.disabled = false;
            alert(result.msg || '发送失败，请稍后重试');
        }
    } catch (error) {
        console.error('发送好友请求失败:', error);
        btn.innerHTML = originalText;
        btn.disabled = false;
        alert('发送失败，请检查网络连接');
    }
}

// ============================================
// 好友列表相关函数
// ============================================

/**
 * 加载好友列表
 */
async function loadFriendsList() {
    try {
        const response = await fetch(`${API_BASE}/friends/list`, {
            credentials: 'include'
        });
        const result = await response.json();

        if (result.code === 200) {
            renderFriendsList(result.data.friends || []);
        } else {
            console.error('加载好友列表失败:', result.msg);
        }
    } catch (error) {
        console.error('加载好友列表失败:', error);
    }
}

/**
 * 渲染好友列表
 */
function renderFriendsList(friends) {
    const container = document.querySelector('.friends-list');
    const countLabel = document.querySelector('.friends-count');
    const statValue = document.querySelector('.stat-value');

    if (!container) return;

    // 更新数量显示
    if (countLabel) {
        countLabel.textContent = `共 ${friends.length} 位`;
    }
    if (statValue) {
        statValue.textContent = friends.length;
    }

    if (friends.length === 0) {
        container.innerHTML = `
            <div class="empty-state" style="padding: 40px; text-align: center; color: var(--text-light);">
                <i class="fas fa-user-friends" style="font-size: 48px; margin-bottom: 16px; display: block;"></i>
                <p>还没有好友，快去匹配吧！</p>
            </div>
        `;
        return;
    }

    container.innerHTML = friends.map(friend => `
        <div class="friend-card" onclick="viewFriendDetail('${friend.student_id}')" style="cursor: pointer;">
            <div class="friend-avatar">
                ${friend.has_avatar && friend.user_id
                    ? `<img src="/get_avatar/${friend.user_id}" alt="${friend.username}" style="width: 100%; height: 100%; object-fit: cover; border-radius: 50%;" onerror="this.style.display='none'; this.parentElement.innerHTML='<i class=\\'fas fa-user\\'></i>';">`
                    : '<i class="fas fa-user"></i>'
                }
            </div>
            <div class="friend-info">
                <div class="friend-name">${friend.username}</div>
                <div style="font-size: 12px; color: var(--text-light); margin-top: 4px;">
                    <i class="fas fa-graduation-cap"></i> ${friend.grade || '未知年级'}
                </div>
            </div>
            <i class="fas fa-chevron-right" style="color: var(--text-light); font-size: 12px;"></i>
        </div>
    `).join('');
}

/**
 * 查看好友详情
 */
async function viewFriendDetail(studentId) {
    try {
        const response = await fetch(`${API_BASE}/friends/detail/${studentId}`, {
            credentials: 'include'
        });
        const result = await response.json();

        if (result.code === 200) {
            showFriendDetailModal(result.data);
        } else {
            alert(result.msg || '获取好友详情失败');
        }
    } catch (error) {
        console.error('获取好友详情失败:', error);
        alert('获取好友详情失败，请稍后重试');
    }
}

/**
 * 显示好友详情弹窗
 */
function showFriendDetailModal(friend) {
    // 创建模态框
    const modal = document.createElement('div');
    modal.id = 'friendDetailModal';
    modal.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.5);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 2000;
        padding: 20px;
    `;

    const interestsHtml = friend.hobbies && friend.hobbies.length > 0
        ? friend.hobbies.map(hobby => `<span class="user-tag">${hobby}</span>`).join('')
        : '<span style="color: var(--text-light); font-size: 13px;">暂无兴趣爱好</span>';

    const contactHtml = [];
    if (friend.wechat) contactHtml.push(`<div style="margin-bottom: 8px;"><i class="fab fa-weixin" style="color: #07c160; width: 20px;"></i> 微信: ${friend.wechat}</div>`);
    if (friend.qq) contactHtml.push(`<div style="margin-bottom: 8px;"><i class="fab fa-qq" style="color: #12b7f5; width: 20px;"></i> QQ: ${friend.qq}</div>`);
    if (friend.phone) contactHtml.push(`<div><i class="fas fa-phone" style="color: var(--primary-color); width: 20px;"></i> 电话: ${friend.phone}</div>`);

    modal.innerHTML = `
        <div style="background: var(--card-bg); border-radius: 24px; width: 100%; max-width: 340px; max-height: 80vh; overflow-y: auto; animation: slideUp 0.3s ease-out;">
            <div style="padding: 30px; text-align: center; position: relative;">
                <button onclick="closeFriendDetailModal()" style="position: absolute; top: 15px; right: 15px; width: 32px; height: 32px; border: none; background: rgba(0, 94, 166, 0.1); border-radius: 50%; cursor: pointer; color: var(--text-secondary);">
                    <i class="fas fa-times"></i>
                </button>

                <div class="user-avatar" style="width: 100px; height: 100px; margin: 0 auto 15px;">
                    ${friend.has_avatar && friend.user_id
                        ? `<img src="/get_avatar/${friend.user_id}" alt="${friend.username}" style="width: 100%; height: 100%; object-fit: cover; border-radius: 50%;" onerror="this.style.display='none'; this.parentElement.innerHTML='<i class=\\'fas fa-user\\' style=\\'font-size: 40px;\\'></i>';">`
                        : '<i class="fas fa-user" style="font-size: 40px;"></i>'
                    }
                </div>

                <h3 style="font-size: 22px; font-weight: 700; color: var(--text-primary); margin-bottom: 8px;">${friend.username}</h3>
                <div style="font-size: 13px; color: var(--text-secondary); margin-bottom: 15px;">
                    <i class="fas fa-graduation-cap"></i> ${friend.grade || '未知年级'} · ${friend.college || '未知学院'}
                </div>

                <div class="interests-section" style="text-align: left; margin-bottom: 20px;">
                    <div class="common-interests-title">
                        <i class="fas fa-heart"></i> 兴趣爱好
                    </div>
                    <div class="user-tags" style="justify-content: flex-start;">
                        ${interestsHtml}
                    </div>
                </div>

                <div style="background: var(--primary-gradient-light); border-radius: 12px; padding: 16px; text-align: left; font-size: 14px; color: var(--text-primary);">
                    <div style="font-weight: 600; margin-bottom: 12px; color: var(--primary-color);">
                        <i class="fas fa-address-card"></i> 联系方式
                    </div>
                    ${contactHtml.length > 0 ? contactHtml.join('') : '<span style="color: var(--text-light);">对方未填写联系方式</span>'}
                </div>

                <div style="margin-top: 15px; font-size: 12px; color: var(--text-light);">
                    成为好友时间: ${friend.friend_since || '未知'}
                </div>
            </div>
        </div>
    `;

    modal.addEventListener('click', function(e) {
        if (e.target === modal) {
            closeFriendDetailModal();
        }
    });

    document.body.appendChild(modal);
    document.body.style.overflow = 'hidden';
}

/**
 * 关闭好友详情弹窗
 */
function closeFriendDetailModal() {
    const modal = document.getElementById('friendDetailModal');
    if (modal) {
        modal.remove();
        document.body.style.overflow = '';
    }
}

// ============================================
// 页面初始化增强
// ============================================

// 在原有的 DOMContentLoaded 事件中添加以下调用：
// 将以下代码合并到原有的 document.addEventListener('DOMContentLoaded', ...) 中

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

// ============================================
// 页面切换增强
// ============================================

// 修改原有的 switchPage 函数，添加好友页面加载逻辑
// 在 switchPage 函数的页面特定初始化部分添加：
/*
function switchPage(pageName) {
    // ... 原有代码 ...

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
}
*/
