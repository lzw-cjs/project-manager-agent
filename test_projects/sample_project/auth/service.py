"""认证服务 - 故意包含一些代码问题用于测试"""
import hashlib
import json
import time
from typing import Optional, Dict, List


class AuthService:
    """认证服务类"""

    def __init__(self, db_connection, cache_client, logger, config, secret_key, token_expiry):
        self.db = db_connection
        self.cache = cache_client
        self.logger = logger
        self.config = config
        self.secret_key = secret_key
        self.token_expiry = token_expiry

    def authenticate(self, username, password, device_id, ip_address, user_agent, remember_me):
        """认证用户 - 参数过多"""
        # 高复杂度函数
        if not username:
            return {"error": "用户名不能为空"}
        if not password:
            return {"error": "密码不能为空"}

        user = self.db.find_user(username)
        if not user:
            self.logger.warning(f"用户不存在: {username}")
            return {"error": "用户名或密码错误"}

        if user.get("locked"):
            if time.time() - user.get("lock_time", 0) < 3600:
                return {"error": "账户已锁定"}
            else:
                self.db.unlock_user(username)

        hashed_password = hashlib.md5(password.encode()).hexdigest()  # 不安全的哈希
        if user["password"] != hashed_password:
            attempts = user.get("failed_attempts", 0) + 1
            self.db.update_failed_attempts(username, attempts)
            if attempts >= 5:
                self.db.lock_user(username, time.time())
            return {"error": "用户名或密码错误"}

        # 生成 token
        token = self._generate_token(user)

        # 缓存
        if remember_me:
            self.cache.set(f"token:{token}", json.dumps(user), 86400 * 30)
        else:
            self.cache.set(f"token:{token}", json.dumps(user), 3600)

        # 记录日志
        self.logger.info(f"用户 {username} 登录成功, IP: {ip_address}")

        return {
            "token": token,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "role": user.get("role", "user"),
            }
        }

    def _generate_token(self, user):
        """生成 token - 过于简单的实现"""
        import base64
        data = f"{user['id']}:{user['username']}:{time.time()}"
        return base64.b64encode(data.encode()).decode()

    def validate_token(self, token):
        """验证 token"""
        cached = self.cache.get(f"token:{token}")
        if cached:
            return json.loads(cached)
        return None

    def change_password(self, username, old_password, new_password):
        """修改密码"""
        user = self.db.find_user(username)
        if not user:
            return {"error": "用户不存在"}

        old_hash = hashlib.md5(old_password.encode()).hexdigest()
        if user["password"] != old_hash:
            return {"error": "旧密码错误"}

        new_hash = hashlib.md5(new_password.encode()).hexdigest()
        self.db.update_password(username, new_hash)
        return {"success": True}

    def reset_password(self, email):
        """重置密码"""
        user = self.db.find_by_email(email)
        if not user:
            return {"error": "邮箱未注册"}

        # 生成随机密码
        import random
        import string
        new_password = ''.join(random.choices(string.ascii_letters + string.digits, k=12))
        new_hash = hashlib.md5(new_password.encode()).hexdigest()
        self.db.update_password(user["username"], new_hash)

        # 发送邮件（这里只是示例）
        self._send_email(email, "密码重置", f"您的新密码是: {new_password}")

        return {"success": True, "message": "新密码已发送到您的邮箱"}

    def _send_email(self, to, subject, body):
        """发送邮件"""
        # 模拟发送
        print(f"发送邮件到 {to}: {subject}")
