"""用户模型"""
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime


@dataclass
class User:
    """用户模型"""
    id: int
    username: str
    email: str
    password_hash: str
    role: str = "user"
    created_at: datetime = None
    is_active: bool = True

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
        }


@dataclass
class UserProfile:
    """用户档案"""
    user_id: int
    nickname: str = ""
    avatar: str = ""
    bio: str = ""
    phone: str = ""
    address: str = ""

    def validate(self):
        if len(self.nickname) > 50:
            raise ValueError("昵称过长")
        if self.phone and not self.phone.isdigit():
            raise ValueError("手机号格式错误")
