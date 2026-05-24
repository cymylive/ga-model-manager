#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具函数模块
提供各种通用的工具函数
"""

import os
import json
import hashlib
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import re

def setup_logging(log_dir: str = "logs", log_level: str = "INFO") -> logging.Logger:
    """设置日志记录"""
    # 确保日志目录存在
    os.makedirs(log_dir, exist_ok=True)
    
    # 创建日志记录器
    logger = logging.getLogger("model_manager")
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # 清除已有的处理器
    logger.handlers.clear()
    
    # 创建格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 文件处理器
    log_file = os.path.join(log_dir, f"model_manager_{datetime.now().strftime('%Y%m%d')}.log")
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

def calculate_file_hash(file_path: str) -> str:
    """计算文件的MD5哈希值"""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception:
        return ""

def safe_json_loads(json_str: str) -> Optional[Dict[str, Any]]:
    """安全地解析JSON字符串"""
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return None

def safe_json_dumps(obj: Any, indent: int = 2) -> str:
    """安全地将对象转换为JSON字符串"""
    try:
        return json.dumps(obj, indent=indent, ensure_ascii=False)
    except (TypeError, ValueError):
        return "{}"

def validate_api_key(api_key: str) -> bool:
    """验证API密钥格式"""
    if not api_key or len(api_key) < 10:
        return False
    
    # 检查常见的API密钥格式
    patterns = [
        r'^sk-[a-zA-Z0-9]{20,}$',  # OpenAI格式
        r'^eyJ[a-zA-Z0-9+/=-]{100,}$',  # JWT格式
        r'^[a-zA-Z0-9]{32}$',  # 32字符密钥
        r'^[a-zA-Z0-9]{64}$',  # 64字符密钥
    ]
    
    return any(re.match(pattern, api_key) for pattern in patterns)

def validate_model_name(model_name: str) -> bool:
    """验证模型名称格式"""
    if not model_name or len(model_name) < 2:
        return False
    
    # 模型名称通常包含字母、数字、连字符、斜杠等
    pattern = r'^[a-zA-Z0-9\-_/\.]+$'
    return re.match(pattern, model_name) is not None

def validate_url(url: str) -> bool:
    """验证URL格式"""
    if not url:
        return False
    
    # 简单的URL验证
    pattern = r'^https?://[a-zA-Z0-9\-\.]+(:[0-9]+)?(/.*)?$'
    return re.match(pattern, url) is not None

def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"

def format_duration(seconds: float) -> str:
    """格式化持续时间"""
    if seconds < 1:
        return f"{seconds*1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.0f}s"
    else:
        hours = int(seconds // 3600)
        remaining_minutes = int((seconds % 3600) // 60)
        return f"{hours}h {remaining_minutes}m"

def truncate_text(text: str, max_length: int = 100) -> str:
    """截断文本"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."

def get_unique_filename(base_path: str, extension: str = "") -> str:
    """获取唯一的文件名"""
    if not extension.startswith('.'):
        extension = '.' + extension
    
    counter = 1
    while True:
        if counter == 1:
            filename = f"{base_path}{extension}"
        else:
            filename = f"{base_path}_{counter}{extension}"
        
        if not os.path.exists(filename):
            return filename
        
        counter += 1

def ensure_directory_exists(directory: str) -> bool:
    """确保目录存在"""
    try:
        os.makedirs(directory, exist_ok=True)
        return True
    except Exception:
        return False

def clean_filename(filename: str) -> str:
    """清理文件名，移除不安全的字符"""
    # 移除或替换不安全的字符
    unsafe_chars = r'[<>:"/\\|?*]'
    cleaned = re.sub(unsafe_chars, '_', filename)
    
    # 移除开头和结尾的点（Windows文件名限制）
    cleaned = cleaned.strip('.')
    
    # 如果文件名为空，使用默认名称
    if not cleaned:
        cleaned = "unnamed"
    
    return cleaned

def get_file_info(file_path: str) -> Dict[str, Any]:
    """获取文件信息"""
    try:
        stat = os.stat(file_path)
        return {
            'size': stat.st_size,
            'modified': datetime.fromtimestamp(stat.st_mtime),
            'created': datetime.fromtimestamp(stat.st_ctime),
            'readable': os.access(file_path, os.R_OK),
            'writable': os.access(file_path, os.W_OK),
            'exists': True
        }
    except Exception:
        return {
            'exists': False,
            'size': 0,
            'modified': None,
            'created': None,
            'readable': False,
            'writable': False
        }

def merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """合并两个字典"""
    result = dict1.copy()
    result.update(dict2)
    return result

def deep_merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """深度合并两个字典"""
    result = dict1.copy()
    
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = value
    
    return result

def remove_duplicates(items: List[Any], key_func: Optional[callable] = None) -> List[Any]:
    """移除列表中的重复项"""
    if key_func is None:
        return list(dict.fromkeys(items))
    else:
        seen = set()
        result = []
        for item in items:
            key = key_func(item)
            if key not in seen:
                seen.add(key)
                result.append(item)
        return result

def chunk_list(items: List[Any], chunk_size: int) -> List[List[Any]]:
    """将列表分块"""
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]

def flatten_list(nested_list: List[List[Any]]) -> List[Any]:
    """展平嵌套列表"""
    return [item for sublist in nested_list for item in sublist]

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """安全除法，避免除零错误"""
    try:
        return numerator / denominator if denominator != 0 else default
    except Exception:
        return default

def parse_rate_limit(headers: Dict[str, str]) -> Dict[str, Any]:
    """解析速率限制头信息"""
    rate_info = {
        'remaining': None,
        'limit': None,
        'reset': None,
        'used': None
    }
    
    # 常见的速率限制头
    rate_headers = {
        'x-ratelimit-remaining': 'remaining',
        'x-ratelimit-limit': 'limit',
        'x-ratelimit-reset': 'reset',
        'x-ratelimit-used': 'used'
    }
    
    for header, key in rate_headers.items():
        if header in headers:
            try:
                rate_info[key] = int(headers[header])
            except ValueError:
                pass
    
    return rate_info

def create_backup_config(config_data: Dict[str, Any], backup_dir: str) -> str:
    """创建配置备份"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = os.path.join(backup_dir, f"config_backup_{timestamp}.json")
    
    try:
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
        return backup_file
    except Exception:
        return ""

def load_backup_config(backup_file: str) -> Optional[Dict[str, Any]]:
    """加载配置备份"""
    try:
        with open(backup_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None

def get_system_info() -> Dict[str, Any]:
    """获取系统信息"""
    import platform
    import psutil
    
    return {
        'platform': platform.system(),
        'platform_version': platform.version(),
        'architecture': platform.architecture(),
        'processor': platform.processor(),
        'python_version': platform.python_version(),
        'cpu_count': psutil.cpu_count(),
        'memory_total': psutil.virtual_memory().total,
        'memory_available': psutil.virtual_memory().available,
        'disk_usage': {
            'total': psutil.disk_usage('/').total,
            'used': psutil.disk_usage('/').used,
            'free': psutil.disk_usage('/').free
        }
    }