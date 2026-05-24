#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模型发现模块
负责自动获取和检测可用的模型信息
"""

import requests
import json
import time
from typing import Dict, List, Optional, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class ModelDiscovery:
    """模型发现器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = 30
        self.cache = {}
        self.cache_lock = threading.Lock()
        
        # 已知的API端点
        self.api_endpoints = {
            'openai': {
                'base_url': 'https://api.openai.com/v1',
                'models_url': '/models',
                'headers': {'Authorization': 'Bearer YOUR_API_KEY'}
            },
            'glm': {
                'base_url': 'https://open.bigmodel.cn/api/paas/v4',
                'models_url': '/models',
                'headers': {'Authorization': 'Bearer YOUR_API_KEY'}
            },
            'deepseek': {
                'base_url': 'https://api.deepseek.com',
                'models_url': '/models',
                'headers': {'Authorization': 'Bearer YOUR_API_KEY'}
            },
            'anthropic': {
                'base_url': 'https://api.anthropic.com',
                'models_url': '/v1/models',
                'headers': {'x-api-key': 'YOUR_API_KEY'}
            }
        }
    
    def get_models_from_api(self, api_key: str, base_url: str, 
                          models_url: str, provider: str) -> List[Dict[str, Any]]:
        """从API获取模型列表"""
        try:
            headers = {'Authorization': f'Bearer {api_key}'}
            
            # 某些API需要特殊头部
            if provider == 'anthropic':
                headers = {'x-api-key': api_key}
            
            response = self.session.get(
                f"{base_url}{models_url}",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # 不同API的响应格式不同
                if 'data' in data:
                    # OpenAI格式
                    models = data['data']
                elif 'models' in data:
                    # Anthropic格式
                    models = data['models']
                else:
                    models = []
                
                # 格式化模型信息
                formatted_models = []
                for model in models:
                    model_info = {
                        'name': model.get('id', model.get('name', '')),
                        'provider': provider,
                        'description': model.get('description', ''),
                        'created': model.get('created', ''),
                        'max_tokens': model.get('max_tokens', 0),
                        'status': 'available'
                    }
                    formatted_models.append(model_info)
                
                return formatted_models
            else:
                return []
                
        except Exception as e:
            print(f"获取{provider}模型失败: {str(e)}")
            return []
    
    def detect_available_models(self, api_configs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测可用的模型"""
        available_models = []
        
        def test_single_config(config):
            try:
                provider = config.get('provider', 'unknown')
                api_key = config.get('apikey', '')
                base_url = config.get('apibase', '')
                models_url = config.get('models_url', '/models')
                
                if not api_key or not base_url:
                    return None
                
                models = self.get_models_from_api(api_key, base_url, models_url, provider)
                
                # 添加配置信息
                for model in models:
                    model['config'] = config
                    model['provider_display'] = self.get_provider_display_name(provider)
                
                return models
                
            except Exception as e:
                print(f"测试配置失败: {str(e)}")
                return None
        
        # 使用线程池并行测试
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(test_single_config, config) for config in api_configs]
            
            for future in as_completed(futures):
                result = future.result()
                if result:
                    available_models.extend(result)
        
        return available_models
    
    def get_provider_display_name(self, provider: str) -> str:
        """获取提供商显示名称"""
        provider_names = {
            'openai': 'OpenAI',
            'glm': '智谱AI',
            'deepseek': 'DeepSeek',
            'anthropic': 'Anthropic',
            'kilo': 'Kilo AI'
        }
        return provider_names.get(provider, provider)
    
    def get_mock_models(self) -> List[Dict[str, Any]]:
        """获取模拟模型列表（用于测试）"""
        return [
            {
                'name': 'gpt-4',
                'provider': 'openai',
                'provider_display': 'OpenAI',
                'description': 'GPT-4 模型',
                'created': '2023-01-01',
                'max_tokens': 8192,
                'status': 'available'
            },
            {
                'name': 'gpt-4-turbo',
                'provider': 'openai',
                'provider_display': 'OpenAI',
                'description': 'GPT-4 Turbo 模型',
                'created': '2023-11-01',
                'max_tokens': 128000,
                'status': 'available'
            },
            {
                'name': 'glm-4',
                'provider': 'glm',
                'provider_display': '智谱AI',
                'description': 'GLM-4 模型',
                'created': '2024-01-01',
                'max_tokens': 128000,
                'status': 'available'
            },
            {
                'name': 'glm-4v',
                'provider': 'glm',
                'provider_display': '智谱AI',
                'description': 'GLM-4V 多模态模型',
                'created': '2024-03-01',
                'max_tokens': 128000,
                'status': 'available'
            },
            {
                'name': 'deepseek-v4',
                'provider': 'deepseek',
                'provider_display': 'DeepSeek',
                'description': 'DeepSeek-V4 模型',
                'created': '2024-06-01',
                'max_tokens': 128000,
                'status': 'available'
            },
            {
                'name': 'claude-3-opus',
                'provider': 'anthropic',
                'provider_display': 'Anthropic',
                'description': 'Claude 3 Opus 模型',
                'created': '2024-03-01',
                'max_tokens': 200000,
                'status': 'available'
            },
            {
                'name': 'claude-3-sonnet',
                'provider': 'anthropic',
                'provider_display': 'Anthropic',
                'description': 'Claude 3 Sonnet 模型',
                'created': '2024-03-01',
                'max_tokens': 200000,
                'status': 'available'
            }
        ]
    
    def test_model_connection(self, model_info: Dict[str, Any]) -> Dict[str, Any]:
        """测试模型连接"""
        try:
            config = model_info.get('config', {})
            api_key = config.get('apikey', '')
            base_url = config.get('apibase', '')
            model_name = model_info.get('name', '')
            
            if not api_key or not base_url or not model_name:
                return {
                    'success': False,
                    'error': '缺少必要参数',
                    'response_time': 0
                }
            
            # 构造测试请求
            headers = {'Authorization': f'Bearer {api_key}'}
            data = {
                'model': model_name,
                'messages': [
                    {'role': 'user', 'content': 'Hello, this is a test message.'}
                ],
                'max_tokens': 50
            }
            
            start_time = time.time()
            
            response = self.session.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=data,
                timeout=15
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                return {
                    'success': True,
                    'response_time': response_time,
                    'status': 'normal'
                }
            else:
                return {
                    'success': False,
                    'error': f'HTTP {response.status_code}',
                    'response_time': response_time
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'response_time': 0
            }
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """获取模型详细信息"""
        # 从缓存中查找
        with self.cache_lock:
            if model_name in self.cache:
                return self.cache[model_name]
        
        # 这里可以实现从数据库或其他来源获取模型详细信息
        # 目前返回基本信息
        model_info = {
            'name': model_name,
            'description': f'{model_name} 模型',
            'provider': 'unknown',
            'max_tokens': 4096,
            'supports_functions': True,
            'supports_vision': False,
            'pricing': {
                'input_per_1k': 0.01,
                'output_per_1k': 0.03
            }
        }
        
        # 更新缓存
        with self.cache_lock:
            self.cache[model_name] = model_info
        
        return model_info
    
    def clear_cache(self):
        """清除缓存"""
        with self.cache_lock:
            self.cache.clear()
    
    def get_supported_providers(self) -> List[Dict[str, Any]]:
        """获取支持的提供商列表"""
        return [
            {
                'name': 'openai',
                'display_name': 'OpenAI',
                'description': 'OpenAI API 服务',
                'base_url': 'https://api.openai.com/v1',
                'models_url': '/models',
                'auth_type': 'bearer'
            },
            {
                'name': 'glm',
                'display_name': '智谱AI',
                'description': '智谱AI GLM 模型',
                'base_url': 'https://open.bigmodel.cn/api/paas/v4',
                'models_url': '/models',
                'auth_type': 'bearer'
            },
            {
                'name': 'deepseek',
                'display_name': 'DeepSeek',
                'description': 'DeepSeek API 服务',
                'base_url': 'https://api.deepseek.com',
                'models_url': '/models',
                'auth_type': 'bearer'
            },
            {
                'name': 'anthropic',
                'display_name': 'Anthropic',
                'description': 'Anthropic Claude 模型',
                'base_url': 'https://api.anthropic.com',
                'models_url': '/v1/models',
                'auth_type': 'x-api-key'
            }
        ]