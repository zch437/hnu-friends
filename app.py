"""
============================================
海南大学校园交友平台 - Flask后端服务
============================================
版本: v2.0
作者: Claude
功能: 用户认证、资料管理、爱好管理
============================================
"""

from flask import Flask, request, jsonify, session, send_from_directory, redirect
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os

# ============================================
# 文件上传配置
# ============================================
UPLOAD_FOLDER = 'uploads/avatars'
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB 限制

def allowed_file(filename):
    """
    【作用】检查文件扩展名是否在允许列表中
    【数据流向】输入: filename(文件名) → 处理: 检查扩展名 → 输出: bool(是否允许)
    【使用场景】用户上传头像时，验证文件格式是否合法
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ============================================
# 应用配置
# ============================================

app = Flask(__name__)
# 生产环境请通过环境变量注入密钥，避免硬编码在代码中
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', '196438de31d50c3af907caa37973d098d4229ba8ce48705e8d75e4d2a7be225b')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hainanu.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# 创建上传目录
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# 初始化扩展
db = SQLAlchemy(app)
CORS(app, supports_credentials=True)

# ============================================
# 数据库模型定义
# ============================================

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    username = db.Column(db.String(50), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    avatar = db.Column(db.LargeBinary, nullable=True)  # BLOB 存储头像二进制数据
    avatar_type = db.Column(db.String(20), default='')  # 头像图片类型: image/png, image/jpeg 等
    gender = db.Column(db.String(10), default='')
    college = db.Column(db.String(100), default='')
    grade = db.Column(db.String(20), default='')
    wechat = db.Column(db.String(50), default='')
    qq = db.Column(db.String(20), default='')
    phone = db.Column(db.String(20), default='')
    create_time = db.Column(db.DateTime, default=datetime.now)
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    hobbies = db.relationship('UserHobby', backref='user', lazy=True, cascade='all, delete-orphan')

    def to_dict(self, include_private=False):
        data = {
            'id': self.id,
            'student_id': self.student_id,
            'username': self.username,
            'has_avatar': self.avatar is not None,  # 返回是否有头像的标记
            'gender': self.gender,
            'college': self.college,
            'grade': self.grade,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None
        }
        if include_private:
            data.update({
                'wechat': self.wechat,
                'qq': self.qq,
                'phone': self.phone
            })
        return data

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class UserHobby(db.Model):
    __tablename__ = 'user_hobbies'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.String(20), db.ForeignKey('users.student_id'), nullable=False)
    hobby1 = db.Column(db.String(50), default='')
    hobby2 = db.Column(db.String(50), default='')
    hobby3 = db.Column(db.String(50), default='')
    hobby4 = db.Column(db.String(50), default='')
    hobby5 = db.Column(db.String(50), default='')
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def get_hobbies_list(self):
        hobbies = [self.hobby1, self.hobby2, self.hobby3, self.hobby4, self.hobby5]
        return [h for h in hobbies if h]

    def to_dict(self):
        return {
            'hobbies': self.get_hobbies_list(),
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S') if self.update_time else None
        }

# ============================================
# 工具函数
# ============================================

def api_response(code=200, msg='操作成功', data=None):
    """
    【作用】统一封装API响应格式
    【数据流向】输入: code状态码/msg消息/data数据 → 处理: 组装JSON → 输出: JSON响应
    【使用场景】所有接口返回数据时统一调用，保证响应格式一致
    【返回格式】{"code": 200, "msg": "xxx", "data": {...}}
    """
    response = {
        'code': code,
        'msg': msg,
        'data': data if data is not None else {}
    }
    return jsonify(response), code

def login_required(f):
    """
    【作用】登录验证装饰器 - 保护需要登录才能访问的接口
    【数据流向】输入: 被装饰函数 → 检查: session中是否有student_id → 输出: 原函数执行结果或401错误
    【使用场景】装饰需要登录的API接口，如获取个人资料、更新资料等
    【用法】@login_required 装饰在路由函数上方
    """
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'student_id' not in session:
            return api_response(401, "请先登录")
        return f(*args, **kwargs)
    return decorated_function

def init_database():
    """
    【作用】初始化数据库 - 创建所有表并生成测试数据
    【数据流向】无输入 → 处理: 创建表结构+测试用户 → 输出: 控制台打印完成信息
    【使用场景】服务器启动时调用，确保数据库表结构已创建
    【副作用】如果表不存在会自动创建，同时创建一个测试账号(20230010001/123456)
    """
    with app.app_context():
        db.create_all()
        # 创建虚拟测试用户
        print("[OK] 数据库初始化完成")

# ============================================
# 内存过滤存储（重启后清空）
# ============================================
# 结构: {student_id: [excluded_student_id1, excluded_student_id2, ...]}
match_exclude_cache = {}

def get_excluded_users(student_id):
    """
    【作用】获取当前用户已排除的匹配用户列表（已匹配过或跳过的用户）
    【数据流向】输入: student_id(当前用户学号) → 查询: match_exclude_cache内存缓存 → 输出: 被排除用户ID集合
    【使用场景】匹配算法中使用，避免重复推荐同一用户
    【注意】数据存储在内存中，服务器重启后会清空
    """
    return match_exclude_cache.get(student_id, set())

def exclude_user(student_id, exclude_student_id):
    """
    【作用】将用户添加到排除列表（匹配后或跳过后调用）
    【数据流向】输入: student_id(当前用户)/exclude_student_id(要排除的用户) → 处理: 添加到内存缓存 → 输出: 无
    【使用场景】用户完成一次匹配后，将该匹配对象加入排除列表避免重复匹配
    【注意】数据存储在内存中，服务器重启后会清空
    """
    if student_id not in match_exclude_cache:
        match_exclude_cache[student_id] = set()
    match_exclude_cache[student_id].add(exclude_student_id)

# ============================================
# 匹配算法
# ============================================

def calculate_match_score(current_user, target_user):
    """
    【作用】计算两个用户之间的匹配度分数（匹配算法核心）
    【数据流向】输入: current_user(当前用户对象)/target_user(目标用户对象) →
              处理: 比较年级+兴趣爱好 → 输出: 匹配结果字典

    【匹配规则】
    1. 基础分：50分
    2. 同年级：+50分（模拟同校区）
    3. 每有一个相同兴趣：+10分
    4. 兴趣加分最多100分（封顶）
    5. 最终匹配度 ≥80% 才会推荐

    【返回数据】{
        'score': 总分,
        'match_percent': 匹配百分比,
        'common_hobbies': 共同兴趣列表,
        'is_match': 是否达到匹配标准(≥80分)
    }
    """
    score = 50  # 基础分

    # 获取用户校区（从 college 字段提取或根据其他逻辑）
    # 这里简化处理：同年级视为同校区（或可以根据实际需求修改）
    # 实际应该有一个 campus 字段，这里先用 grade 模拟
    if current_user.grade == target_user.grade:
        score += 50  # 同校区 +50分

    # 获取兴趣列表
    current_hobbies = set()
    target_hobbies = set()

    current_hobby_record = UserHobby.query.filter_by(student_id=current_user.student_id).first()
    target_hobby_record = UserHobby.query.filter_by(student_id=target_user.student_id).first()

    if current_hobby_record:
        current_hobbies = set(current_hobby_record.get_hobbies_list())
    if target_hobby_record:
        target_hobbies = set(target_hobby_record.get_hobbies_list())

    # 计算相同兴趣
    common_hobbies = current_hobbies & target_hobbies
    interest_score = min(len(common_hobbies) * 10, 100)  # 最多100分封顶
    score += interest_score

    return {
        'score': score,
        'match_percent': score,  # 分数即百分比
        'common_hobbies': list(common_hobbies),
        'is_match': score >= 80  # ≥80% 才算匹配成功
    }

def get_grade_display(grade):
    """
    【作用】将年级数字转换为中文显示（如2024→大一）
    【数据流向】输入: grade(年级数字如'2024') → 处理: 计算与当前年份差值 → 输出: 中文年级(如'大一')
    【使用场景】前端展示用户年级时统一转换，如匹配结果、好友列表、个人资料等
    【转换规则】2025年入学→大一, 2024年入学→大二, 2023年入学→大三, 2022年入学→大四
    """
    if not grade:
        return ''
    try:
        grade_int = int(grade)
        current_year = 2025  # 假设当前是2025年
        diff = current_year - grade_int
        grade_map = {0: '大一', 1: '大二', 2: '大三', 3: '大四'}
        return grade_map.get(diff, f'{grade}级')
    except:
        return f'{grade}级'

# ============================================
# 用户认证接口
# ============================================

# ============================================
# 用户认证接口
# ============================================

@app.route('/api/register', methods=['POST'])
def register():
    """
    【作用】用户注册接口 - 处理新用户注册请求
    【请求方式】POST
    【数据流向】前端表单数据 → 验证(学号/密码/姓名) → 检查学号是否已存在 → 创建用户记录 → 返回注册结果

    【接收参数】{
        "student_id": "学号(11位数字)",
        "password": "密码(至少6位)",
        "name": "真实姓名",
        "wechat": "微信号(可选)",
        "qq": "QQ号(可选)",
        "phone": "手机号(可选)"
    }

    【返回结果】{
        "code": 200成功/400参数错误/409学号已存在,
        "msg": "提示消息",
        "data": {"student_id": "学号", "username": "姓名"}
    }

    【副作用】成功后在users表创建用户记录，在user_hobbies表创建空的爱好记录
    """
    try:
        data = request.get_json()
        if not data: return api_response(400, '请求数据不能为空')

        student_id = data.get('student_id', '').strip()
        password = data.get('password', '')
        username = data.get('name', '').strip()

        if not student_id: return api_response(400, '学号不能为空')
        if not password or len(password) < 6: return api_response(400, '密码不能少于6位')
        if not username: return api_response(400, '姓名不能为空')

        if User.query.filter_by(student_id=student_id).first():
            return api_response(409, '该学号已注册')

        new_user = User(
            student_id=student_id,
            username=username,
            wechat=data.get('wechat', ''),
            qq=data.get('qq', ''),
            phone=data.get('phone', '')
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        hobby = UserHobby(student_id=student_id)
        db.session.add(hobby)
        db.session.commit()

        return api_response(200, '注册成功', {'student_id': student_id, 'username': username})
    except Exception as e:
        db.session.rollback()
        return api_response(500, f'注册失败: {str(e)}')

@app.route('/api/login', methods=['POST'])
def login():
    """
    【作用】用户登录接口 - 验证学号和密码
    【请求方式】POST
    【数据流向】前端表单数据 → 查询用户 → 验证密码 → 写入session → 返回登录结果

    【接收参数】{
        "student_id": "学号",
        "password": "密码"
    }

    【返回结果】{
        "code": 200成功/401账号或密码错误,
        "msg": "提示消息",
        "data": {"student_id": "学号", "username": "姓名"}
    }

    【副作用】登录成功后设置session：student_id和username，用于后续接口身份验证
    """
    try:
        data = request.get_json()
        if not data: return api_response(400, '请求数据不能为空')

        student_id = data.get('student_id', '').strip()
        password = data.get('password', '')

        user = User.query.filter_by(student_id=student_id).first()
        if not user or not user.check_password(password):
            return api_response(401, '学号或密码错误')

        session['student_id'] = user.student_id
        session['username'] = user.username
        return api_response(200, '登录成功', {
            'student_id': user.student_id,
            'username': user.username
        })
    except Exception as e:
        return api_response(500, f'登录失败: {str(e)}')


@app.route('/api/logout', methods=['POST'])
def logout():
    """
    【作用】用户登出接口 - 清除用户session
    """
    # ====================== 【登出日志】 ======================
    print("=" * 60)
    print("🔒 【后端登出接口被调用】")
    # 打印登出前的 session（看是谁登出）
    print(f"👤 登出用户学号：{session.get('student_id', '未登录')}")
    print(f"👤 登出用户姓名：{session.get('username', '未登录')}")

    # 执行登出（清空session）
    session.clear()

    print("✅ 登出成功：session 已全部清空")
    print("=" * 60)
    # ==========================================================

    return api_response(200, '登出成功')
# ============================================
# 资料接口
# ============================================

@app.route('/api/get_profile')
@login_required
def get_profile():
    user = User.query.filter_by(student_id=session['student_id']).first()
    if not user: return api_response(404, '用户不存在')

    # ===================== 【读取日志】 =====================
    print("=" * 60)
    print("📥 【读取个人资料】后端成功读取到以下数据：")
    print(f"学号：{user.student_id}")
    print(f"微信：{user.wechat}")
    print(f"QQ：{user.qq}")
    print(f"电话：{user.phone}")
    print("=" * 60)

    return api_response(200, '获取成功', user.to_dict(include_private=True))


@app.route('/api/update_profile', methods=['POST'])
@login_required
def update_profile():
    """
    【作用】更新当前登录用户的个人资料
    【请求方式】POST
    【数据流向】前端提交修改数据 → 验证用户存在 → 更新指定字段 → 提交数据库 → 返回更新后数据

    【权限要求】需要登录

    【接收参数】JSON格式，可包含以下字段：
    {
        "username": "姓名",
        "gender": "性别(男/女)",
        "college": "学院名称",
        "grade": "年级(如2024)",
        "wechat": "微信号",
        "qq": "QQ号",
        "phone": "电话号码"
    }
    （注：学号和密码不能通过此接口修改）

    【返回结果】{
        "code": 200/404,
        "msg": "提示消息",
        "data": 更新后的完整用户资料
    }

    【副作用】更新users表中对应记录，并自动更新update_time字段
    """
    user = User.query.filter_by(student_id=session['student_id']).first()
    if not user: return api_response(404, '用户不存在')

    data = request.get_json() or {}

    # ===================== 【日志：后端收到前端发来的数据】 =====================
    print("=" * 70)
    print("📥 【后端 /api/update_profile 收到前端修改数据】")
    print(f"👤 用户学号：{user.student_id}")
    print(f"📦 收到的完整数据：{data}")
    print("🔍 实际要修改的字段：")
    fields = ['username', 'gender', 'college', 'grade', 'wechat', 'qq', 'phone']
    for f in fields:
        if f in data:
            print(f"   ✅ {f}: {data[f]}")
    print("=" * 70)
    # ==========================================================================

    for f in fields:
        if f in data: setattr(user, f, data[f])

    db.session.commit()
    return api_response(200, '更新成功', user.to_dict(include_private=True))
# ============================================
# 爱好接口
# ============================================

@app.route('/api/get_hobbies')
@login_required
def get_hobbies():
    """
    【作用】获取当前用户的兴趣爱好列表
    【请求方式】GET
    【数据流向】从session获取student_id → 查询user_hobbies表 → 返回爱好列表

    【权限要求】需要登录

    【逻辑说明】如果用户没有爱好记录，会自动创建一条空记录

    【返回结果】{
        "code": 200,
        "msg": "成功",
        "data": {
            "hobbies": ["爱好1", "爱好2", ...],
            "update_time": "更新时间"
        }
    }
    """
    h = UserHobby.query.filter_by(student_id=session['student_id']).first()
    if not h:
        h = UserHobby(student_id=session['student_id'])
        db.session.add(h)
        db.session.commit()
    return api_response(200, '成功', h.to_dict())

@app.route('/api/update_hobbies', methods=['POST'])
@login_required
def update_hobbies():
    """
    【作用】更新当前用户的兴趣爱好列表（最多5个）
    【请求方式】POST
    【数据流向】前端提交爱好数组 → 查询或创建用户爱好记录 → 更新5个hobby字段 → 提交数据库

    【权限要求】需要登录

    【接收参数】{
        "hobbies": ["爱好1", "爱好2", "爱好3", "爱好4", "爱好5"]  // 最多5个
    }

    【存储方式】数据库中hobby1~hobby5共5个字段，前端数组按顺序映射到这5个字段

    【返回结果】{
        "code": 200,
        "msg": "爱好更新成功",
        "data": {}
    }

    【副作用】更新user_hobbies表中对应记录
    """
    data = request.get_json()
    hobbies = data.get('hobbies', [])
    h = UserHobby.query.filter_by(student_id=session['student_id']).first() or UserHobby(student_id=session['student_id'])
    h.hobby1 = hobbies[0] if len(hobbies)>=1 else ''
    h.hobby2 = hobbies[1] if len(hobbies)>=2 else ''
    h.hobby3 = hobbies[2] if len(hobbies)>=3 else ''
    h.hobby4 = hobbies[3] if len(hobbies)>=4 else ''
    h.hobby5 = hobbies[4] if len(hobbies)>=5 else ''
    db.session.add(h)
    db.session.commit()
    return api_response(200, '爱好更新成功')

# ============================================
# 检查登录
# ============================================

@app.route('/api/check_login')
def check_login():
    """
    【作用】检查当前用户是否已登录
    【请求方式】GET
    【数据流向】检查session中是否有student_id → 返回登录状态

    【无需登录】此接口无需登录即可访问

    【返回结果】已登录时：{
        "code": 200,
        "msg": "已登录",
        "data": {
            "is_logged_in": true,
            "student_id": "学号"
        }
    }
    未登录时：{
        "code": 200,
        "msg": "未登录",
        "data": {"is_logged_in": false}
    }

    【使用场景】页面加载时调用，根据登录状态决定显示内容
    """
    if 'student_id' in session:
        return api_response(200, '已登录', {
            'is_logged_in': True,
            'student_id': session['student_id']
        })
    return api_response(200, '未登录', {'is_logged_in': False})

# ============================================
# 头像上传接口（BLOB存储版）
# ============================================

# 允许的图片格式及对应的 MIME 类型
ALLOWED_IMAGE_TYPES = {
    'image/jpeg': 'jpg',
    'image/jpg': 'jpg',
    'image/png': 'png',
    'image/webp': 'webp'
}

# 最大头像文件大小：2MB
MAX_AVATAR_SIZE = 2 * 1024 * 1024


@app.route('/api/upload_avatar', methods=['POST'])
@login_required
def upload_avatar():
    """
    【作用】上传用户头像 - 接收图片文件并存储到数据库BLOB字段
    【请求方式】POST (multipart/form-data)
    【数据流向】前端上传图片文件 → 格式校验(jpg/jpeg/png/webp) → 大小校验(≤2MB) →
              读取二进制 → 存入users表的avatar字段 → 返回上传结果

    【权限要求】需要登录

    【请求参数】form-data格式：
        avatar: 图片文件 (必需)

    【校验规则】
    1. 文件格式：只允许 jpg, jpeg, png, webp
    2. 文件大小：最大 2MB

    【返回结果】{
        "code": 200/400/404/500,
        "msg": "提示消息",
        "data": {"has_avatar": true}
    }

    【副作用】更新users表的avatar(二进制数据)和avatar_type(MIME类型)字段
    """
    try:
        if 'avatar' not in request.files:
            return api_response(400, '未找到上传文件')

        file = request.files['avatar']
        if file.filename == '':
            return api_response(400, '未选择文件')

        # 检查文件类型
        file_type = file.content_type or file.mimetype
        if file_type not in ALLOWED_IMAGE_TYPES:
            return api_response(400, '只允许上传 jpg, jpeg, png, webp 格式的图片')

        # 读取文件数据
        file_data = file.read()

        # 检查文件大小
        if len(file_data) > MAX_AVATAR_SIZE:
            return api_response(400, f'图片大小不能超过 2MB')

        # 获取当前用户
        user = User.query.filter_by(student_id=session['student_id']).first()
        if not user:
            return api_response(404, '用户不存在')

        # 将图片二进制数据存入数据库
        user.avatar = file_data
        user.avatar_type = file_type
        db.session.commit()

        return api_response(200, '上传成功', {'has_avatar': True})

    except Exception as e:
        db.session.rollback()
        app.logger.error(f'头像上传失败: {str(e)}')
        return api_response(500, f'上传失败: {str(e)}')


@app.route('/get_avatar/<int:user_id>')
def get_avatar(user_id):
    """
    【作用】根据用户ID获取头像图片（返回二进制图片数据）
    【请求方式】GET
    【数据流向】URL参数user_id → 查询users表的avatar字段 → 返回图片二进制数据

    【URL参数】
        user_id: 用户数字ID (如 /get_avatar/123)

    【返回结果】
        成功: 返回图片二进制数据，Content-Type为对应图片格式
        失败: 404错误，"头像不存在"

    【缓存策略】设置Cache-Control: public, max-age=86400 (缓存1天)

    【使用场景】前端通过<img src="/get_avatar/123">显示用户头像
    """
    try:
        user = User.query.get(user_id)
        if not user or not user.avatar:
            # 返回默认头像或404
            return '头像不存在', 404

        # 确定 MIME 类型
        mime_type = user.avatar_type if user.avatar_type else 'image/png'

        # 返回二进制数据
        from flask import make_response
        response = make_response(user.avatar)
        response.headers['Content-Type'] = mime_type
        response.headers['Cache-Control'] = 'public, max-age=86400'  # 缓存1天
        return response

    except Exception as e:
        app.logger.error(f'获取头像失败: {str(e)}')
        return '获取头像失败', 500


@app.route('/get_avatar_by_student_id/<student_id>')
def get_avatar_by_student_id(student_id):
    """
    【作用】根据学号获取头像图片（用于好友列表等场景）
    【请求方式】GET
    【数据流向】URL参数student_id → 查询users表 → 返回avatar字段的二进制图片数据

    【URL参数】
        student_id: 用户学号 (如 /get_avatar_by_student_id/20230010001)

    【返回结果】
        成功: 返回图片二进制数据
        失败: 404错误，"头像不存在"

    【缓存策略】设置Cache-Control: public, max-age=86400 (缓存1天)

    【使用场景】好友列表中显示头像，使用学号更方便
    """
    try:
        user = User.query.filter_by(student_id=student_id).first()
        if not user or not user.avatar:
            return '头像不存在', 404

        mime_type = user.avatar_type if user.avatar_type else 'image/png'

        from flask import make_response
        response = make_response(user.avatar)
        response.headers['Content-Type'] = mime_type
        response.headers['Cache-Control'] = 'public, max-age=86400'
        return response

    except Exception as e:
        app.logger.error(f'获取头像失败: {str(e)}')
        return '获取头像失败', 500


# 保留旧路由以兼容（可选，建议逐步迁移）
@app.route('/uploads/avatars/<filename>')
def serve_avatar(filename):
    """
    【作用】【已弃用】旧版文件存储兼容路由
    【说明】早期版本头像以文件形式存储在uploads/avatars目录下，
          新版改为数据库存储BLOB字段。此路由用于兼容旧头像链接。

    【数据流向】filename → 检查本地文件是否存在 → 返回文件或404

    【返回结果】
        文件存在: 返回图片文件
        文件不存在: 404，"头像不存在"

    【注意】新项目应使用 /get_avatar/<user_id> 或 /get_avatar_by_student_id/<student_id>
    """
    old_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(old_path):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    return '头像不存在', 404

# ============================================
# 用户统计接口
# ============================================

@app.route('/api/user_count')
def get_user_count():
    """
    【作用】获取平台注册用户的总人数
    【请求方式】GET
    【数据流向】查询users表总记录数 → 返回统计数字

    【无需登录】任何人都可以访问

    【返回结果】{
        "code": 200,
        "msg": "获取成功",
        "data": {"count": 123}
    }

    【使用场景】首页显示"已有XXX位同学加入"等统计信息
    """
    try:
        # 获取用户总数
        count = User.query.count()
        return api_response(200, '获取成功', {'count': count})
    except Exception as e:
        return api_response(500, f'获取失败: {str(e)}')

# ============================================
# 匹配接口
# ============================================
@app.route('/api/match', methods=['POST'])
@login_required
def match_user():
    """
    【新版匹配算法】
    1. 同校区 = 60 分
    2. 每共同兴趣 +10 分
    3. 总分封顶 100 分
    4. ≥80 分匹配成功
    5. 先筛选性别 → 再筛选校区 → 再算分
    """
    try:
        data = request.get_json() or {}
        current_student_id = data.get('user_id') or session['student_id']
        match_gender = data.get('match_gender')

        # 获取当前用户
        current_user = User.query.filter_by(student_id=current_student_id).first()
        if not current_user:
            return api_response(404, '当前用户不存在')

        # 排除列表
        excluded_ids = get_excluded_users(current_student_id)
        excluded_ids.add(current_student_id)

        # ====================== 核心筛选 ======================
        filters = [User.student_id.notin_(list(excluded_ids))]

        # 性别筛选
        if match_gender and match_gender != 'all':
            filters.append(User.gender == match_gender)

        # 同校区（同年级）筛选
        filters.append(User.grade == current_user.grade)
        # ======================================================

        all_users = User.query.filter(*filters).all()

        if not all_users:
            return api_response(404, '当前校区暂无可匹配用户')

        import random
        random.shuffle(all_users)

        matched_user = None
        match_result = None

        for target_user in all_users:
            # ====================== 新算分逻辑 ======================
            score = 60  # 同校区固定 60 分
            common_hobbies = []

            # 获取当前用户的爱好（从 UserHobby 表读取）
            current_hobby_set = set()
            if current_user.hobbies:
                for hobby_item in current_user.hobbies:
                    for h in [hobby_item.hobby1, hobby_item.hobby2, hobby_item.hobby3, hobby_item.hobby4,
                              hobby_item.hobby5]:
                        if h and h.strip():
                            current_hobby_set.add(h.strip())

            # 获取目标用户的爱好
            target_hobby_set = set()
            if target_user.hobbies:
                for hobby_item in target_user.hobbies:
                    for h in [hobby_item.hobby1, hobby_item.hobby2, hobby_item.hobby3, hobby_item.hobby4,
                              hobby_item.hobby5]:
                        if h and h.strip():
                            target_hobby_set.add(h.strip())
            # 计算共同爱好
            common = current_hobby_set & target_hobby_set
            for h in common:
                if h.strip():
                    common_hobbies.append(h.strip())
                    score += 10

            # 封顶 100 分
            score = min(score, 100)
            percent = score
            is_match = score >= 80
            # ==========================================================

            if is_match:
                matched_user = target_user
                match_result = {
                    'score': score,
                    'match_percent': percent,
                    'common_hobbies': common_hobbies,
                    'is_match': True
                }
                break
            else:
                exclude_user(current_student_id, target_user.student_id)

        if not matched_user:
            return api_response(404, '暂时没有找到合适的匹配')

        exclude_user(current_student_id, matched_user.student_id)

        response_data = {
            'user': {
                'user_id': matched_user.id,
                'student_id': matched_user.student_id,
                'username': matched_user.username,
                'display_name': matched_user.username[0] + '同学' if matched_user.username else '某同学',
                'has_avatar': matched_user.avatar is not None,
                'grade': get_grade_display(matched_user.grade),
                'grade_raw': matched_user.grade,
                'campus': matched_user.grade + '级',
                'gender': matched_user.gender,
                'college': matched_user.college
            },
            'match': {
                'score': match_result['score'],
                'percent': match_result['match_percent'],
                'common_hobbies': match_result['common_hobbies']
            }
        }

        # 日志
        print("=" * 80)
        print("✅ 新版匹配算法运行成功")
        print(f"性别筛选: {match_gender}")
        print(f"匹配用户: {matched_user.student_id} | 性别: {matched_user.gender}")
        print(f"校区: {current_user.grade} → 同校区匹配")
        print(f"匹配度: {match_result['match_percent']}%")
        print(f"共同爱好: {match_result['common_hobbies']}")
        print("=" * 80)

        return api_response(200, '匹配成功', response_data)

    except Exception as e:
        return api_response(500, f'匹配失败: {str(e)}')
@app.route('/')
def root():
    """
    【作用】网站根路由 - 自动跳转到登录页面
    【数据流向】访问 / → 302重定向到 /login

    【返回】HTTP 302 重定向响应
    """
    return redirect('/login')

@app.route('/login')
def login_html():
    """
    【作用】登录注册页面路由 - 返回登录注册HTML页面
    【数据流向】访问 /login → 返回项目根目录下的login_register.html文件

    【无需登录】此页面无需登录即可访问

    【返回】HTML页面内容
    """
    return send_from_directory('.', 'login_register.html')

@app.route('/home')
def home_html():
    """
    【作用】主页路由 - 返回应用主页面HTML
    【数据流向】检查session是否登录 → 已登录返回home.html → 未登录跳转到/login

    【权限要求】需要登录，未登录自动重定向到登录页

    【返回】HTML页面内容或302重定向
    """
    if 'student_id' not in session:
        return redirect('/login')
    return send_from_directory('.', 'home.html')

# ============================================
# 好友系统数据库模型和接口
# ============================================

class FriendRequest(db.Model):
    """好友申请表"""
    __tablename__ = 'friend_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    from_student_id = db.Column(db.String(20), db.ForeignKey('users.student_id'), nullable=False)
    to_student_id = db.Column(db.String(20), db.ForeignKey('users.student_id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, rejected
    create_time = db.Column(db.DateTime, default=datetime.now)
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'from_student_id': self.from_student_id,
            'to_student_id': self.to_student_id,
            'status': self.status,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None
        }


class Friend(db.Model):
    """好友关系表"""
    __tablename__ = 'friends'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_student_id = db.Column(db.String(20), db.ForeignKey('users.student_id'), nullable=False)
    friend_student_id = db.Column(db.String(20), db.ForeignKey('users.student_id'), nullable=False)
    create_time = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('user_student_id', 'friend_student_id', name='unique_friendship'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'user_student_id': self.user_student_id,
            'friend_student_id': self.friend_student_id,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None
        }


# ============================================
# 好友申请接口
# ============================================

@app.route('/api/friend_request/send', methods=['POST'])
@login_required
def send_friend_request():
    """
    【作用】发送好友申请给指定用户
    【请求方式】POST
    【数据流向】前端提交目标学号 → 验证不能加自己 → 验证目标用户存在 →
              检查是否已是好友 → 检查是否已发送过申请 → 创建申请记录

    【权限要求】需要登录

    【接收参数】{
        "to_student_id": "目标用户学号"
    }

    【业务规则】
    1. 不能向自己发送申请
    2. 目标用户必须存在
    3. 双方已是好友时不能重复申请
    4. 已发送过pending状态的申请不能重复发送
    5. 如果对方已向你发送申请，提示去消息通知处理

    【返回结果】{
        "code": 200成功/400参数错误/404用户不存在/409重复申请,
        "msg": "提示消息",
        "data": 申请记录详情
    }

    【副作用】在friend_requests表创建一条pending状态的记录
    """
    try:
        data = request.get_json()
        if not data:
            return api_response(400, '请求数据不能为空')

        to_student_id = data.get('to_student_id', '').strip()
        if not to_student_id:
            return api_response(400, '目标用户学号不能为空')

        from_student_id = session['student_id']

        # 不能给自己发送申请
        if from_student_id == to_student_id:
            return api_response(400, '不能向自己发送好友申请')

        # 检查目标用户是否存在
        target_user = User.query.filter_by(student_id=to_student_id).first()
        if not target_user:
            return api_response(404, '目标用户不存在')

        # 检查是否已经是好友（双向关系都存在才算好友）
        friendship1 = Friend.query.filter(
            (Friend.user_student_id == from_student_id) &
            (Friend.friend_student_id == to_student_id)
        ).first()
        friendship2 = Friend.query.filter(
            (Friend.user_student_id == to_student_id) &
            (Friend.friend_student_id == from_student_id)
        ).first()

        # 只有双向关系都存在才算真正的好友
        if friendship1 and friendship2:
            return api_response(409, '你们已经是好友了')

        # 如果只有单向关系存在（之前被删除过），删除残留记录
        if friendship1:
            db.session.delete(friendship1)
        if friendship2:
            db.session.delete(friendship2)

        # 检查是否已经发送过申请（待处理状态）
        existing_request = FriendRequest.query.filter(
            (FriendRequest.from_student_id == from_student_id) &
            (FriendRequest.to_student_id == to_student_id) &
            (FriendRequest.status == 'pending')
        ).first()
        if existing_request:
            return api_response(409, '已经发送过好友申请，请等待对方处理')

        # 检查对方是否已向你发送申请
        reverse_request = FriendRequest.query.filter(
            (FriendRequest.from_student_id == to_student_id) &
            (FriendRequest.to_student_id == from_student_id) &
            (FriendRequest.status == 'pending')
        ).first()
        if reverse_request:
            return api_response(409, '对方已经向你发送了好友申请，请去消息通知中处理')

        # 创建好友申请
        friend_request = FriendRequest(
            from_student_id=from_student_id,
            to_student_id=to_student_id,
            status='pending'
        )
        db.session.add(friend_request)
        db.session.commit()

        return api_response(200, '好友申请已发送', friend_request.to_dict())

    except Exception as e:
        db.session.rollback()
        return api_response(500, f'发送失败: {str(e)}')


@app.route('/api/friend_request/received', methods=['GET'])
@login_required
def get_received_friend_requests():
    """
    【作用】获取当前用户收到的好友申请列表（待处理状态）
    【请求方式】GET
    【数据流向】从session获取学号 → 查询friend_requests表pending状态的记录 →
              关联查询发送者用户信息 → 组装返回数据

    【权限要求】需要登录

    【返回结果】{
        "code": 200,
        "msg": "获取成功",
        "data": {
            "requests": [
                {
                    "request_id": 申请ID,
                    "create_time": "申请时间",
                    "sender": {
                        "user_id": 发送者ID,
                        "student_id": "学号",
                        "username": "姓名",
                        "has_avatar": true/false,
                        "grade": "年级(如'大一')",
                        "college": "学院",
                        "hobbies": [爱好列表]
                    }
                }
            ],
            "unread_count": 未读数量
        }
    }
    """
    try:
        student_id = session['student_id']

        # 查询待处理的申请
        requests = FriendRequest.query.filter(
            (FriendRequest.to_student_id == student_id) &
            (FriendRequest.status == 'pending')
        ).order_by(FriendRequest.create_time.desc()).all()

        # 组装数据
        result = []
        for req in requests:
            sender = User.query.filter_by(student_id=req.from_student_id).first()
            if sender:
                # 获取发送者的兴趣爱好
                hobbies = UserHobby.query.filter_by(student_id=sender.student_id).first()
                hobbies_list = hobbies.get_hobbies_list() if hobbies else []

                result.append({
                    'request_id': req.id,
                    'create_time': req.create_time.strftime('%Y-%m-%d %H:%M:%S') if req.create_time else None,
                    'sender': {
                        'user_id': sender.id,  # 添加用户ID
                        'student_id': sender.student_id,
                        'username': sender.username,
                        'has_avatar': sender.avatar is not None,  # 返回是否有头像
                        'grade': get_grade_display(sender.grade),
                        'college': sender.college,
                        'hobbies': hobbies_list[:5]  # 最多返回5个爱好
                    }
                })

        return api_response(200, '获取成功', {'requests': result, 'unread_count': len(result)})

    except Exception as e:
        return api_response(500, f'获取失败: {str(e)}')


@app.route('/api/friend_request/unread_count', methods=['GET'])
@login_required
def get_unread_request_count():
    """
    【作用】获取当前用户未读（待处理）好友申请的数量（用于显示小红点）
    【请求方式】GET
    【数据流向】从session获取学号 → 统计friend_requests表pending状态的数量 → 返回数字

    【权限要求】需要登录

    【返回结果】{
        "code": 200,
        "msg": "获取成功",
        "data": {"count": 3}  // 待处理申请数量
    }

    【使用场景】首页定时轮询，有新申请时在消息入口显示小红点数字
    """
    try:
        student_id = session['student_id']
        count = FriendRequest.query.filter(
            (FriendRequest.to_student_id == student_id) &
            (FriendRequest.status == 'pending')
        ).count()

        return api_response(200, '获取成功', {'count': count})

    except Exception as e:
        return api_response(500, f'获取失败: {str(e)}')


@app.route('/api/friend_request/accept', methods=['POST'])
@login_required
def accept_friend_request():
    """
    【作用】同意好友申请 - 双方建立好友关系
    【请求方式】POST
    【数据流向】前端提交申请ID → 验证申请存在且是发给自己的 →
              创建双向好友记录（friend表）→ 更新申请状态为accepted

    【权限要求】需要登录，且只能处理发给自己的申请

    【接收参数】{
        "request_id": 好友申请记录的ID
    }

    【业务规则】
    1. 只能处理status=pending且to_student_id=自己的申请
    2. 在friends表创建双向记录（A的好友是B，B的好友是A）
    3. 更新friend_requests表状态为accepted

    【返回结果】{
        "code": 200/400/404,
        "msg": "已同意好友申请"或错误信息,
        "data": {"friend_student_id": "对方学号"}
    }

    【副作用】
    1. 在friends表插入2条记录（双向关系）
    2. 更新friend_requests对应记录的状态
    """
    try:
        data = request.get_json()
        if not data:
            return api_response(400, '请求数据不能为空')

        request_id = data.get('request_id')
        if not request_id:
            return api_response(400, '申请ID不能为空')

        student_id = session['student_id']

        # 查询申请
        friend_request = FriendRequest.query.filter_by(
            id=request_id,
            to_student_id=student_id,
            status='pending'
        ).first()

        if not friend_request:
            return api_response(404, '好友申请不存在或已处理')

        # 创建双向好友关系
        friend1 = Friend(
            user_student_id=friend_request.from_student_id,
            friend_student_id=friend_request.to_student_id
        )
        friend2 = Friend(
            user_student_id=friend_request.to_student_id,
            friend_student_id=friend_request.from_student_id
        )
        db.session.add(friend1)
        db.session.add(friend2)

        # 更新申请状态
        friend_request.status = 'accepted'

        db.session.commit()

        return api_response(200, '已同意好友申请', {
            'friend_student_id': friend_request.from_student_id
        })

    except Exception as e:
        db.session.rollback()
        return api_response(500, f'处理失败: {str(e)}')


@app.route('/api/friend_request/reject', methods=['POST'])
@login_required
def reject_friend_request():
    """
    【作用】拒绝好友申请 - 将申请状态改为rejected
    【请求方式】POST
    【数据流向】前端提交申请ID → 验证申请存在且是发给自己的 → 更新状态为rejected

    【权限要求】需要登录，且只能处理发给自己的申请

    【接收参数】{
        "request_id": 好友申请记录的ID
    }

    【业务规则】只能拒绝status=pending且to_student_id=自己的申请

    【返回结果】{
        "code": 200/400/404,
        "msg": "已拒绝好友申请"或错误信息,
        "data": {}
    }

    【副作用】更新friend_requests对应记录的状态为rejected
    【注意】与accept不同，reject不会在friends表创建记录
    """
    try:
        data = request.get_json()
        if not data:
            return api_response(400, '请求数据不能为空')

        request_id = data.get('request_id')
        if not request_id:
            return api_response(400, '申请ID不能为空')

        student_id = session['student_id']

        # 查询申请
        friend_request = FriendRequest.query.filter_by(
            id=request_id,
            to_student_id=student_id,
            status='pending'
        ).first()

        if not friend_request:
            return api_response(404, '好友申请不存在或已处理')

        # 更新申请状态为拒绝
        friend_request.status = 'rejected'
        db.session.commit()

        return api_response(200, '已拒绝好友申请')

    except Exception as e:
        db.session.rollback()
        return api_response(500, f'处理失败: {str(e)}')


# ============================================
# 好友列表接口
# ============================================

@app.route('/api/friends/list', methods=['GET'])
@login_required
def get_friends_list():
    """
    【作用】获取当前用户的所有好友列表
    【请求方式】GET
    【数据流向】从session获取学号 → 查询friends表中自己的好友记录 →
              关联查询每个好友的详细信息和爱好 → 组装返回列表

    【权限要求】需要登录

    【返回结果】{
        "code": 200,
        "msg": "获取成功",
        "data": {
            "friends": [
                {
                    "user_id": 好友用户ID,
                    "student_id": "学号",
                    "username": "姓名",
                    "has_avatar": true/false,
                    "gender": "性别",
                    "grade": "年级(如'大一')",
                    "college": "学院",
                    "hobbies": [爱好列表(最多5个)],
                    "friend_since": "成为好友日期"
                }
            ],
            "count": 好友总数
        }
    }

    【说明】只返回单向好友关系（即friends表中user_student_id=自己的记录）
    """
    try:
        student_id = session['student_id']

        # 查询所有好友关系
        friendships = Friend.query.filter_by(user_student_id=student_id).all()

        # 组装数据
        result = []
        for friendship in friendships:
            friend = User.query.filter_by(student_id=friendship.friend_student_id).first()
            if friend:
                # 获取好友的兴趣爱好
                hobbies = UserHobby.query.filter_by(student_id=friend.student_id).first()
                hobbies_list = hobbies.get_hobbies_list() if hobbies else []

                result.append({
                    'user_id': friend.id,  # 添加用户ID用于获取头像
                    'student_id': friend.student_id,
                    'username': friend.username,
                    'has_avatar': friend.avatar is not None,  # 返回是否有头像
                    'gender': friend.gender,
                    'grade': get_grade_display(friend.grade),
                    'college': friend.college,
                    'hobbies': hobbies_list[:5],
                    'friend_since': friendship.create_time.strftime('%Y-%m-%d') if friendship.create_time else None
                })

        return api_response(200, '获取成功', {'friends': result, 'count': len(result)})

    except Exception as e:
        return api_response(500, f'获取失败: {str(e)}')

@app.route('/api/friends/detail/<student_id>', methods=['GET'])
@login_required
def get_friend_detail(student_id):
    """
    【作用】获取指定好友的详细信息（包含联系方式等私密信息）
    【请求方式】GET
    【数据流向】URL参数传入学号 → 验证双向好友关系 →
              查询用户信息和爱好 → 返回包含联系方式的详细资料

    【权限要求】需要登录，且必须与对方是双向好友关系

    【URL参数】
        student_id: 要查看的好友学号

    【安全验证】
    1. 检查当前用户的好友列表中有对方（friendship1）
    2. 检查对方的好友列表中有当前用户（friendship2）
    3. 只有双向关系都存在才返回详细信息，否则返回403权限错误

    【返回结果】{
        "code": 200/403(非好友)/404(用户不存在)/500,
        "msg": "提示消息",
        "data": {
            "user_id": 用户ID,
            "student_id": "学号",
            "username": "姓名",
            "has_avatar": true/false,
            "gender": "性别",
            "grade": "年级",
            "college": "学院",
            "hobbies": [爱好列表],
            "wechat": "微信号",      // 私密信息，仅好友可见
            "qq": "QQ号",           // 私密信息，仅好友可见
            "phone": "电话号码",    // 私密信息，仅好友可见
            "friend_since": "成为好友日期"
        }
    }
    """
    try:
        current_student_id = session['student_id']

        # 检查是否是双向好友关系（必须双方都有记录才算好友）
        friendship1 = Friend.query.filter(
            (Friend.user_student_id == current_student_id) &
            (Friend.friend_student_id == student_id)
        ).first()

        friendship2 = Friend.query.filter(
            (Friend.user_student_id == student_id) &
            (Friend.friend_student_id == current_student_id)
        ).first()

        # 只有双向关系都存在才算好友
        if not friendship1 or not friendship2:
            return api_response(403, '不是好友关系，无法查看详情')

        # 查询用户信息
        user = User.query.filter_by(student_id=student_id).first()
        if not user:
            return api_response(404, '用户不存在')

        # 获取兴趣爱好
        hobbies = UserHobby.query.filter_by(student_id=student_id).first()
        hobbies_list = hobbies.get_hobbies_list() if hobbies else []

        # 组装数据（包含联系方式）
        data = {
            'user_id': user.id,  # 添加用户ID
            'student_id': user.student_id,
            'username': user.username,
            'has_avatar': user.avatar is not None,  # 返回是否有头像
            'gender': user.gender,
            'grade': get_grade_display(user.grade),
            'college': user.college,
            'hobbies': hobbies_list,
            'wechat': user.wechat,
            'qq': user.qq,
            'phone': user.phone,
            'friend_since': friendship1.create_time.strftime('%Y-%m-%d') if friendship1.create_time else None
        }

        # ====================== 【日志：打印所有返回给前端的字段】 ======================
        print("=" * 70)
        print("📌 【好友详情接口】返回给前端的所有字段：")
        print(f"user_id       : {data['user_id']}")
        print(f"student_id    : {data['student_id']}")
        print(f"username      : {data['username']}")
        print(f"has_avatar    : {data['has_avatar']}")
        print(f"gender        : {data['gender']}")
        print(f"grade         : {data['grade']}")
        print(f"college       : {data['college']}")
        print(f"hobbies       : {data['hobbies']}")
        print(f"wechat        : {data['wechat']}")
        print(f"qq            : {data['qq']}")
        print(f"phone         : {data['phone']}")
        print(f"friend_since  : {data['friend_since']}")
        print("=" * 70)
        # ==============================================================================

        return api_response(200, '获取成功', data)

    except Exception as e:
        return api_response(500, f'获取失败: {str(e)}')

@app.route('/api/friends/delete', methods=['POST'])
@login_required
def delete_friend():
    """
    【作用】删除好友 - 单向删除自己的好友关系
    【请求方式】POST
    【数据流向】前端提交好友学号 → 查询自己的好友记录 → 删除该记录

    【权限要求】需要登录

    【接收参数】{
        "friend_student_id": "要删除的好友学号"
    }

    【删除逻辑】只删除friends表中user_student_id=自己且friend_student_id=对方的记录
              （单向删除，对方的好友列表中仍会保留你，直到对方也删除）

    【返回结果】{
        "code": 200/400/404/500,
        "msg": "删除好友成功"或错误信息,
        "data": {}
    }

    【副作用】删除friends表中对应的一条记录
    【注意】此操作不会通知对方，对方需要刷新才能发现你已不在其好友列表
    """
    try:
        data = request.get_json()
        if not data:
            return api_response(400, '请求数据不能为空')

        friend_student_id = data.get('friend_student_id', '').strip()
        if not friend_student_id:
            return api_response(400, '好友学号不能为空')

        current_student_id = session['student_id']

        # 只删除自己的好友关系（单向删除）
        friendship = Friend.query.filter(
            (Friend.user_student_id == current_student_id) &
            (Friend.friend_student_id == friend_student_id)
        ).first()

        if not friendship:
            return api_response(404, '好友关系不存在')

        db.session.delete(friendship)
        db.session.commit()

        return api_response(200, '删除好友成功')

    except Exception as e:
        db.session.rollback()
        return api_response(500, f'删除失败: {str(e)}')


# ============================================
# 消息通知页面路由
# ============================================

@app.route('/notifications')
def notifications_page():
    """
    【作用】消息通知页面路由 - 返回通知页面HTML
    【数据流向】检查session是否登录 → 已登录返回notifications.html → 未登录跳转到/login

    【权限要求】需要登录，未登录自动重定向到登录页

    【返回】HTML页面内容或302重定向

    【页面功能】此页面显示收到的好友申请列表，可以同意或拒绝申请
    """
    if 'student_id' not in session:
        return redirect('/login')
    return send_from_directory('.', 'notifications.html')


# ============================================
# 启动
# ============================================

if __name__ == '__main__':
    init_database()
    print("="*60)
    print("服务器启动成功!")
    print("登录: http://127.0.0.1:5000/login")
    print("主页: http://127.0.0.1:5000/home")
    print("消息通知: http://127.0.0.1:5000/notifications")
    print("="*60)
    app.run(debug=True, host='127.0.0.1', port=5000)
