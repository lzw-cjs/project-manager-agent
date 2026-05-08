"""用户服务"""
from typing import Optional, List, Dict
from .models import User, UserProfile
from auth.service import AuthService  # 循环依赖风险


class UserService:
    """用户服务类"""

    def __init__(self, db, auth_service: AuthService):
        self.db = db
        self.auth = auth_service

    def create_user(self, username, email, password):
        """创建用户"""
        # 检查用户名是否存在
        if self.db.find_user(username):
            return {"error": "用户名已存在"}

        # 检查邮箱是否存在
        if self.db.find_by_email(email):
            return {"error": "邮箱已注册"}

        # 创建用户
        user = User(
            id=self.db.next_id(),
            username=username,
            email=email,
            password_hash=password,  # 直接存储明文密码！
        )
        self.db.save_user(user)

        return {"success": True, "user": user.to_dict()}

    def get_user(self, user_id):
        """获取用户"""
        user = self.db.get_user(user_id)
        if not user:
            return None
        return user.to_dict()

    def update_user(self, user_id, **kwargs):
        """更新用户"""
        user = self.db.get_user(user_id)
        if not user:
            return {"error": "用户不存在"}

        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)

        self.db.save_user(user)
        return {"success": True}

    def delete_user(self, user_id):
        """删除用户"""
        user = self.db.get_user(user_id)
        if not user:
            return {"error": "用户不存在"}

        self.db.delete_user(user_id)
        return {"success": True}

    def list_users(self, page=1, page_size=20, role=None, status=None):
        """列出用户"""
        query = {}
        if role:
            query["role"] = role
        if status:
            query["is_active"] = status == "active"

        users = self.db.query_users(query, page, page_size)
        return [u.to_dict() for u in users]

    def search_users(self, keyword):
        """搜索用户"""
        results = []
        all_users = self.db.get_all_users()
        for user in all_users:
            if (keyword.lower() in user.username.lower() or
                keyword.lower() in user.email.lower()):
                results.append(user.to_dict())
        return results
