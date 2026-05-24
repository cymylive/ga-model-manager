#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
负责GenericAgent配置文件的读取、解析、修改和备份
"""

import os
import re
import json
import shutil
from datetime import datetime
from typing import Dict, List, Optional, Any

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_path: str, backup_dir: str):
        self.config_path = config_path
        self.backup_dir = backup_dir
        self.current_config = {}
        
        # 确保备份目录存在
        os.makedirs(self.backup_dir, exist_ok=True)
    
    def load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
            
            with open(self.config_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.current_config = self._parse_config_content(content)
            return self.current_config
            
        except Exception as e:
            raise Exception(f"加载配置失败: {str(e)}")
    
    def _parse_config_content(self, content: str) -> Dict[str, Any]:
        """解析配置文件内容"""
        config = {}
        
        # 匹配配置块的正则表达式
        config_pattern = r'native_oai_config(_backup\d*)?\s*=\s*{([^}]+)}'
        
        matches = re.findall(config_pattern, content, re.DOTALL)
        
        for match in matches:
            config_name = match[0] if match[0] else 'native_oai_config'
            config_content = match[1]
            
            # 提取配置信息
            config_info = {}
            for line in config_content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip().strip("'\"")
                        value = value.strip().strip("',\"")
                        config_info[key] = value
            
            if config_info:
                config[config_name] = config_info
        
        return config
    
    def backup_config(self) -> str:
        """备份配置文件"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(self.backup_dir, f"mykey_backup_{timestamp}.py")
            
            shutil.copy2(self.config_path, backup_file)
            return backup_file
            
        except Exception as e:
            raise Exception(f"备份配置失败: {str(e)}")
    
    def restore_config(self, backup_file: str) -> bool:
        """从备份文件恢复配置"""
        try:
            if not os.path.exists(backup_file):
                raise FileNotFoundError(f"备份文件不存在: {backup_file}")
            
            shutil.copy2(backup_file, self.config_path)
            self.load_config()
            return True
            
        except Exception as e:
            raise Exception(f"恢复配置失败: {str(e)}")
    
    def add_model_config(self, model_info: Dict[str, Any], config_name: str = None) -> bool:
        """添加模型配置"""
        try:
            if not config_name:
                config_name = f"native_oai_config_backup{len(self.current_config)}"
            
            # 生成配置块
            config_block = self._generate_config_block(model_info, config_name)
            
            # 读取原始文件
            with open(self.config_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 查找插入位置（在最后一个配置块之后）
            insert_pos = self._find_insert_position(content)
            
            # 插入新配置
            new_content = content[:insert_pos] + config_block + '\n\n' + content[insert_pos:]
            
            # 写入文件
            with open(self.config_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            # 更新内存中的配置
            self.current_config[config_name] = model_info
            
            return True
            
        except Exception as e:
            raise Exception(f"添加模型配置失败: {str(e)}")
    
    def _generate_config_block(self, model_info: Dict[str, Any], config_name: str) -> str:
        """生成配置块"""
        config_lines = [
            f"# {config_name} - 自动添加的模型配置",
            f"{config_name} = {{"
        ]
        
        # 添加配置项
        for key, value in model_info.items():
            if value is not None:
                config_lines.append(f"    '{key}': '{value}',")
        
        config_lines.append("}")
        
        return '\n'.join(config_lines)
    
    def _find_insert_position(self, content: str) -> int:
        """查找配置插入位置"""
        # 查找最后一个配置块的位置
        pattern = r'native_oai_config(_backup\d*)?\s*=\s*{[^}]+}'
        matches = list(re.finditer(pattern, content))
        
        if matches:
            # 在最后一个配置块后插入
            last_match = matches[-1]
            insert_pos = last_match.end()
            
            # 查找下一个换行符
            next_newline = content.find('\n', insert_pos)
            if next_newline != -1:
                insert_pos = next_newline + 1
            
            return insert_pos
        else:
            # 如果没有找到配置块，在文件末尾插入
            return len(content)
    
    def remove_model_config(self, config_name: str) -> bool:
        """删除模型配置"""
        try:
            if config_name not in self.current_config:
                raise ValueError(f"配置不存在: {config_name}")
            
            # 读取原始文件
            with open(self.config_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 删除配置块
            pattern = rf'{config_name}\s*=\s*{{[^}}]+}}'
            new_content = re.sub(pattern, '', content)
            
            # 清理多余的空行
            new_content = re.sub(r'\n\s*\n\s*\n', '\n\n', new_content)
            
            # 写入文件
            with open(self.config_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            # 更新内存中的配置
            del self.current_config[config_name]
            
            return True
            
        except Exception as e:
            raise Exception(f"删除模型配置失败: {str(e)}")
    
    def validate_config(self, config_name: str) -> Dict[str, Any]:
        """验证配置"""
        if config_name not in self.current_config:
            raise ValueError(f"配置不存在: {config_name}")
        
        config_info = self.current_config[config_name]
        
        # 必需字段检查
        required_fields = ['name', 'apikey', 'apibase', 'model']
        missing_fields = [field for field in required_fields if field not in config_info]
        
        if missing_fields:
            raise ValueError(f"配置缺少必需字段: {', '.join(missing_fields)}")
        
        # API密钥格式检查
        if not config_info['apikey'].startswith(('sk-', 'eyJ', 'bdbd')):
            raise ValueError("API密钥格式可能不正确")
        
        # 模型名称检查
        if not config_info['model']:
            raise ValueError("模型名称不能为空")
        
        return {
            'valid': True,
            'missing_fields': missing_fields,
            'warnings': []
        }
    
    def get_config_list(self) -> List[Dict[str, Any]]:
        """获取配置列表"""
        config_list = []
        
        for config_name, config_info in self.current_config.items():
            status = "正常" if config_info.get('apikey') else "缺少API密钥"
            
            config_list.append({
                'name': config_name,
                'display_name': config_info.get('name', config_name),
                'model': config_info.get('model', ''),
                'status': status,
                'has_apikey': bool(config_info.get('apikey'))
            })
        
        return config_list
    
    def get_model_names(self) -> List[str]:
        """获取所有模型名称"""
        model_names = []
        for config_info in self.current_config.values():
            model_name = config_info.get('model', '')
            if model_name and model_name not in model_names:
                model_names.append(model_name)
        
        return model_names
    
    def export_config(self, export_path: str) -> bool:
        """导出配置"""
        try:
            export_data = {
                'timestamp': datetime.now().isoformat(),
                'configurations': self.current_config
            }
            
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            raise Exception(f"导出配置失败: {str(e)}")
    
    def import_config(self, import_path: str) -> bool:
        """导入配置"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            if 'configurations' not in import_data:
                raise ValueError("导入文件格式不正确")
            
            # 这里可以实现配置合并逻辑
            # 为了安全，先备份当前配置
            self.backup_config()
            
            # 更新内存中的配置
            self.current_config.update(import_data['configurations'])
            
            return True
            
        except Exception as e:
            raise Exception(f"导入配置失败: {str(e)}")