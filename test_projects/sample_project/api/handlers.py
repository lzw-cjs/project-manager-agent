"""API 处理器 - 高复杂度代码"""
import json
from typing import Dict, Any, Optional
from users.service import UserService
from auth.service import AuthService
from utils.helpers import success_response, error_response


class UserAPIHandler:
    """用户 API 处理器"""

    def __init__(self, user_service: UserService, auth_service: AuthService):
        self.user_service = user_service
        self.auth_service = auth_service

    def handle_request(self, method, path, body=None, headers=None):
        """处理请求 - 极高的圈复杂度"""
        if method == "GET":
            if path == "/users":
                if headers and headers.get("Authorization"):
                    token = headers["Authorization"].replace("Bearer ", "")
                    user = self.auth_service.validate_token(token)
                    if user:
                        if user.get("role") == "admin":
                            page = body.get("page", 1) if body else 1
                            page_size = body.get("page_size", 20) if body else 20
                            return success_response(
                                self.user_service.list_users(page, page_size)
                            )
                        else:
                            return error_response("权限不足", 403)
                    else:
                        return error_response("未授权", 401)
                else:
                    return error_response("缺少认证信息", 401)

            elif path.startswith("/users/"):
                user_id = path.split("/")[-1]
                try:
                    user_id = int(user_id)
                except ValueError:
                    return error_response("无效的用户ID", 400)

                user = self.user_service.get_user(user_id)
                if user:
                    return success_response(user)
                else:
                    return error_response("用户不存在", 404)

        elif method == "POST":
            if path == "/users":
                if body:
                    username = body.get("username")
                    email = body.get("email")
                    password = body.get("password")

                    if not username:
                        return error_response("用户名不能为空", 400)
                    if not email:
                        return error_response("邮箱不能为空", 400)
                    if not password:
                        return error_response("密码不能为空", 400)

                    result = self.user_service.create_user(username, email, password)
                    if "error" in result:
                        return error_response(result["error"], 400)
                    return success_response(result)
                else:
                    return error_response("请求体不能为空", 400)

            elif path == "/auth/login":
                if body:
                    username = body.get("username")
                    password = body.get("password")
                    device_id = body.get("device_id", "")
                    ip_address = body.get("ip_address", "")
                    user_agent = body.get("user_agent", "")
                    remember_me = body.get("remember_me", False)

                    result = self.auth_service.authenticate(
                        username, password, device_id, ip_address, user_agent, remember_me
                    )
                    if "error" in result:
                        return error_response(result["error"], 401)
                    return success_response(result)
                else:
                    return error_response("请求体不能为空", 400)

        elif method == "PUT":
            if path.startswith("/users/"):
                user_id = path.split("/")[-1]
                try:
                    user_id = int(user_id)
                except ValueError:
                    return error_response("无效的用户ID", 400)

                if body:
                    result = self.user_service.update_user(user_id, **body)
                    if "error" in result:
                        return error_response(result["error"], 400)
                    return success_response(result)
                else:
                    return error_response("请求体不能为空", 400)

        elif method == "DELETE":
            if path.startswith("/users/"):
                user_id = path.split("/")[-1]
                try:
                    user_id = int(user_id)
                except ValueError:
                    return error_response("无效的用户ID", 400)

                result = self.user_service.delete_user(user_id)
                if "error" in result:
                    return error_response(result["error"], 400)
                return success_response(result)

        return error_response("未知的请求", 400)
