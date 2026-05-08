"""工具函数 - 包含重复代码"""
import hashlib
import json
import re
from typing import Any, Dict, List, Optional


def validate_email(email):
    """验证邮箱"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_phone(phone):
    """验证手机号"""
    pattern = r'^1[3-9]\d{9}$'
    return re.match(pattern, phone) is not None


def hash_password(password):
    """哈希密码"""
    return hashlib.md5(password.encode()).hexdigest()


def verify_password(password, hashed):
    """验证密码"""
    return hash_password(password) == hashed


def format_response(code, message, data=None):
    """格式化响应"""
    response = {
        "code": code,
        "message": message,
    }
    if data is not None:
        response["data"] = data
    return response


def success_response(data=None, message="success"):
    """成功响应"""
    return format_response(200, message, data)


def error_response(message="error", code=500):
    """错误响应"""
    return format_response(code, message)


def paginate(items, page=1, page_size=20):
    """分页"""
    start = (page - 1) * page_size
    end = start + page_size
    return items[start:end]


def safe_json_loads(text, default=None):
    """安全的 JSON 解析"""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


def truncate_string(text, max_length=100, suffix="..."):
    """截断字符串"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def flatten_dict(d, parent_key='', sep='.'):
    """扁平化字典"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def deep_merge(dict1, dict2):
    """深度合并字典"""
    result = dict1.copy()
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result
