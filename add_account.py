# -*- coding: utf-8 -*-
from app import app, db
from app import User, UserHobby
from werkzeug.security import generate_password_hash
from datetime import datetime
import random

# 海南大学常见学院
COLLEGES = [
    '信息与通信工程学院', '计算机科学与技术学院', '海洋学院', '经济与管理学院',
    '人文传播学院', '法学院', '外国语学院', '理学院', '生命科学学院',
    '环境与植物保护学院', '土木建筑工程学院', '机电工程学院', '食品学院'
]

# 🔥 统一校区：全部海甸校区
CAMPUS = '海甸校区'

# 年级选项
GRADES = ['2021', '2022', '2023', '2024', '2025']

# 性别（中文：男、女，各10人）
GENDERS = ['男', '女']

# 高频兴趣（大量重复，方便测试匹配算法）
FREQUENT_HOBBIES = [
    '篮球', '王者荣耀', '考研', '干饭人', '跑步/夜跑', 'KTV唱K',
    '社恐', '自习搭子', '原神', '电影爱好者', '羽毛球', '旅行出游'
]

def create_fake_users(count=20):
    """插入20个海甸校区假用户"""
    with app.app_context():
        # 清空原有数据（可选，方便重置）
        db.session.query(UserHobby).delete()
        db.session.query(User).delete()
        db.session.commit()
        print("✅ 原有用户数据已清空")

        users = []
        for i in range(count):
            # 学号：20240010001 递增
            student_id = f'2024001{i+100:03d}'

            # 男女各半（中文）
            gender = GENDERS[i % 2]

            # 基础信息
            name = f'海甸_{student_id}'
            password = '123456'  # 统一密码，可自行修改
            college = random.choice(COLLEGES)
            grade = random.choice(GRADES)

            # 联系方式
            wechat = f'hd_{student_id}'
            qq = f'{random.randint(100000, 999999)}'
            phone = f'138{random.randint(1000000, 9999999)}'

            # 创建用户（校区固定为海甸）
            user = User(
                student_id=student_id,
                username=name,
                password_hash=generate_password_hash(password),
                gender=gender,
                college=college,
                grade=grade,
                wechat=wechat,
                qq=qq,
                phone=phone
            )
            users.append(user)
            db.session.add(user)

        db.session.commit()
        print(f"✅ 成功创建 {count} 个海甸校区用户！")

        # 为每个用户填充5个爱好（大量重复）
        create_fake_hobbies(users)

def create_fake_hobbies(users):
    """为海甸校区用户生成重复爱好"""
    with app.app_context():
        for user in users:
            # 随机选5个高频爱好（保证重复）
            selected = random.sample(FREQUENT_HOBBIES, 5)

            hobby = UserHobby(
                student_id=user.student_id,
                hobby1=selected[0],
                hobby2=selected[1],
                hobby3=selected[2],
                hobby4=selected[3],
                hobby5=selected[4]
            )
            db.session.add(hobby)

        db.session.commit()
        print("✅ 20个海甸校区用户的爱好已写入（大量重复）")

if __name__ == '__main__':
    create_fake_users(20)