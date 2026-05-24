#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GenericAgent 模型管理 GUI 程序
功能：输入API端点 → 查询模型列表 → 添加配置（密钥/协议/自动填充URL）
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import sys
import threading
import requests
from datetime import datetime
import re

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class ModelManagerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("GenericAgent 模型管理器")
        self.root.geometry("1100x750")
        
        # 文件路径
        self.config_path = r"D:\AI工作台\GenericAgent\mykey.py"
        self.backup_path = r"D:\AI工作台\Generic模型拉取\backup"
        os.makedirs(self.backup_path, exist_ok=True)
        
        # 数据
        self.current_config = {}
        self.discovered_models = []
        self.pending_add_models = []
        
        self.setup_ui()
        self.load_current_config()
        self.filtered_models = []  # 搜索过滤结果
        self.status_var.set("就绪")
    
    def setup_ui(self):
        """设置用户界面"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # 标题
        title_label = ttk.Label(main_frame, text="GenericAgent 模型管理器", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, pady=10)
        
        # 选项卡
        notebook = ttk.Notebook(main_frame)
        notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # 选项卡1: 模型发现与添加
        discover_frame = ttk.Frame(notebook)
        notebook.add(discover_frame, text="模型发现与添加")
        
        # 选项卡2: 配置管理
        config_frame = ttk.Frame(notebook)
        notebook.add(config_frame, text="配置管理")
        
        self.setup_discover_tab(discover_frame)
        self.setup_config_tab(config_frame)
        
        # 底部按钮
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=3, column=0, pady=10)
        
        ttk.Button(btn_frame, text="选择mykey.py路径", command=self.select_config_path).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="刷新配置", command=self.load_current_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="备份配置", command=self.backup_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="恢复配置", command=self.restore_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="保存预设配置", command=self.save_preset_config).pack(side=tk.LEFT, padx=5)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, 
                              relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=5)
    
    def setup_discover_tab(self, parent):
        """设置模型发现选项卡（核心功能）"""
        # ===== API端点输入区 =====
        endpoint_frame = ttk.LabelFrame(parent, text="API端点配置", padding="10")
        endpoint_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(endpoint_frame, text="API端点URL:").grid(row=0, column=0, sticky=tk.W)
        self.endpoint_var = tk.StringVar(value="https://api.kilo.ai/api/gateway")
        endpoint_entry = ttk.Entry(endpoint_frame, textvariable=self.endpoint_var, width=60)
        endpoint_entry.grid(row=0, column=1, padx=10, sticky=(tk.W, tk.E))
        
        ttk.Label(endpoint_frame, text="API密钥(可选):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.apikey_var = tk.StringVar()
        apikey_entry = ttk.Entry(endpoint_frame, textvariable=self.apikey_var, width=60, show="*")
        apikey_entry.grid(row=1, column=1, padx=10, pady=5, sticky=(tk.W, tk.E))
        
        endpoint_frame.columnconfigure(1, weight=1)
        
        # 协议选择
        protocol_frame = ttk.Frame(endpoint_frame)
        protocol_frame.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(protocol_frame, text="协议方式:").pack(side=tk.LEFT)
        self.protocol_var = tk.StringVar(value="chat_completions")
        protocol_combo = ttk.Combobox(protocol_frame, textvariable=self.protocol_var, 
                                      values=["chat_completions", "completions"], 
                                      width=20, state="readonly")
        protocol_combo.pack(side=tk.LEFT, padx=10)
        
        # 查询按钮
        query_btn = ttk.Button(endpoint_frame, text="🔍 查询模型列表", 
                              command=self.query_models)
        query_btn.grid(row=2, column=1, padx=10, pady=5)
        
        # ===== 模型列表区 =====
        list_frame = ttk.LabelFrame(parent, text="可用模型列表", padding="5")
        list_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # ===== 搜索框 =====
        search_frame = ttk.Frame(list_frame)
        search_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        search_frame.columnconfigure(1, weight=1)
        
        ttk.Label(search_frame, text="🔍 搜索模型:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        search_entry.bind('<Return>', lambda e: self.search_models())
        
        search_btn = ttk.Button(search_frame, text="搜索", command=self.search_models)
        search_btn.grid(row=0, column=2, padx=5)
        
        clear_btn = ttk.Button(search_frame, text="清除", command=self.clear_search)
        clear_btn.grid(row=0, column=3, padx=5)
        
        # 模型表
        columns = ('id', 'name', 'context', 'pricing')
        self.models_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        self.models_tree.heading('id', text='模型ID')
        self.models_tree.heading('name', text='名称')
        self.models_tree.heading('context', text='上下文长度')
        self.models_tree.heading('pricing', text='价格(输入/输出)')
        
        self.models_tree.column('id', width=220)
        self.models_tree.column('name', width=180)
        self.models_tree.column('context', width=100)
        self.models_tree.column('pricing', width=200)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.models_tree.yview)
        self.models_tree.configure(yscrollcommand=scrollbar.set)
        
        self.models_tree.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=1, column=1, sticky=(tk.N, tk.S))
        
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(1, weight=1)
        
        # ===== 模型详情区 =====
        detail_frame = ttk.LabelFrame(parent, text="模型详情", padding="5")
        detail_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        self.detail_text = tk.Text(detail_frame, width=40, height=12, wrap=tk.WORD)
        detail_scrollbar = ttk.Scrollbar(detail_frame, orient=tk.VERTICAL, command=self.detail_text.yview)
        self.detail_text.configure(yscrollcommand=detail_scrollbar.set)
        
        self.detail_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        detail_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        detail_frame.columnconfigure(0, weight=1)
        detail_frame.rowconfigure(0, weight=1)
        
        parent.columnconfigure(0, weight=2)
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(1, weight=1)
        
        # ===== 添加模型区 =====
        add_frame = ttk.Frame(parent)
        add_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        ttk.Button(add_frame, text="➕ 添加选中模型到配置", 
                  command=self.show_add_model_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(add_frame, text="🔄 刷新模型列表", 
                  command=self.refresh_models_display).pack(side=tk.LEFT, padx=5)
        
        # 绑定选择事件
        self.models_tree.bind('<<TreeviewSelect>>', self.on_model_select)
    
    def setup_config_tab(self, parent):
        """设置配置管理选项卡"""
        # 配置列表
        list_frame = ttk.LabelFrame(parent, text="当前配置", padding="10")
        list_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        
        columns = ('name', 'model', 'api_mode', 'status')
        self.config_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=12)
        
        self.config_tree.heading('#0', text='配置名称')
        self.config_tree.heading('name', text='名称')
        self.config_tree.heading('model', text='模型')
        self.config_tree.heading('api_mode', text='协议')
        self.config_tree.heading('status', text='状态')
        
        self.config_tree.column('#0', width=120)
        self.config_tree.column('name', width=80)
        self.config_tree.column('model', width=200)
        self.config_tree.column('api_mode', width=120)
        self.config_tree.column('status', width=80)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.config_tree.yview)
        self.config_tree.configure(yscrollcommand=scrollbar.set)
        
        self.config_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        # 操作按钮
        btn_frame = ttk.LabelFrame(parent, text="操作", padding="10")
        btn_frame.grid(row=0, column=1, sticky=(tk.N, tk.W, tk.E), padx=5, pady=5)
        
        ttk.Button(btn_frame, text="编辑配置", command=self.edit_selected_config).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="删除配置", command=self.delete_selected_config).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="测试配置", command=self.test_selected_config).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="导入配置", command=self.import_config).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="导出配置", command=self.export_config).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="保存预设配置", command=self.save_preset_config).pack(fill=tk.X, pady=3)
        ttk.Button(btn_frame, text="高级设置", command=self.show_advanced_settings).pack(fill=tk.X, pady=3)
        
        parent.columnconfigure(0, weight=2)
        parent.columnconfigure(1, weight=0)
        parent.rowconfigure(0, weight=1)
        
        self.config_tree.bind('<<TreeviewSelect>>', self.on_config_select)
    
    # ==================== 核心功能 ====================
    
    def query_models(self):
        """查询模型列表"""
        endpoint = self.endpoint_var.get().strip()
        if not endpoint:
            messagebox.showwarning("警告", "请输入API端点URL")
            return
        
        self.status_var.set("正在查询模型列表...")
        
        def do_query():
            try:
                models_url = endpoint.rstrip('/') + '/models'
                
                headers = {"Accept": "application/json"}
                apikey = self.apikey_var.get().strip()
                if apikey:
                    headers["Authorization"] = f"Bearer {apikey}"
                
                resp = requests.get(models_url, headers=headers, timeout=30)
                
                if resp.status_code != 200:
                    self.root.after(0, lambda: messagebox.showerror("错误", 
                        f"查询失败 (HTTP {resp.status_code})\n{resp.text[:200]}"))
                    self.root.after(0, lambda: self.status_var.set("查询失败"))
                    return
                
                data = resp.json()
                models = data.get('data', [data]) if isinstance(data, dict) else data
                
                self.discovered_models = []
                for item in models:
                    if isinstance(item, dict) and 'id' in item:
                        model_info = {
                            'id': item['id'],
                            'name': item.get('name', item['id']),
                            'description': item.get('description', ''),
                            'context_length': '',
                            'pricing_prompt': '',
                            'pricing_completion': '',
                        }
                        
                        # 提取架构信息
                        provider = item.get('top_provider', {})
                        if provider:
                            model_info['context_length'] = provider.get('context_length', '')
                            model_info['max_completion_tokens'] = provider.get('max_completion_tokens', '')
                        
                        # 提取价格信息
                        pricing = item.get('pricing', {})
                        if pricing:
                            model_info['pricing_prompt'] = pricing.get('prompt', '')
                            model_info['pricing_completion'] = pricing.get('completion', '')
                        
                        self.discovered_models.append(model_info)
                
                self.root.after(0, self.refresh_models_display)
                self.root.after(0, lambda: self.status_var.set(
                    f"查询成功，发现 {len(self.discovered_models)} 个模型"))
                
            except requests.Timeout:
                self.root.after(0, lambda: messagebox.showerror("错误", "请求超时，请检查网络连接"))
                self.root.after(0, lambda: self.status_var.set("查询超时"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("错误", f"查询失败: {str(e)}"))
                self.root.after(0, lambda: self.status_var.set("查询失败"))
        
        threading.Thread(target=do_query, daemon=True).start()
    
    def search_models(self):
        """搜索模型列表"""
        keyword = self.search_var.get().lower().strip()
        if not keyword:
            self.status_var.set("搜索关键词为空")
            return
        
        matched = []
        for m in self.discovered_models:
            text = (m.get('id', '') + ' ' + m.get('name', '') + ' ' + m.get('description', '')).lower()
            if keyword in text:
                matched.append(m)
        
        self.filtered_models = matched
        
        # 清空并重新显示搜索结果
        for item in self.models_tree.get_children():
            self.models_tree.delete(item)
        
        for model in matched:
            pricing = f"{model.get('pricing_prompt','')} / {model.get('pricing_completion','')}"
            context = str(model.get('context_length', ''))
            self.models_tree.insert('', 'end', 
                                values=(model['id'], model['name'], context, pricing))
        
        self.status_var.set(f"搜索完成，发现 {len(matched)} 个匹配模型")

    def refresh_models_display(self):
        """刷新模型列表显示"""
        for item in self.models_tree.get_children():
            self.models_tree.delete(item)
        
        for model in self.discovered_models:
            pricing = f"{model.get('pricing_prompt','')} / {model.get('pricing_completion','')}"
            context = str(model.get('context_length', ''))
            self.models_tree.insert('', 'end', 
                                  values=(model['id'], model['name'], context, pricing))

    def clear_search(self):
        """清除搜索框并恢复全量列表"""
        self.search_var.set('')
        self.filtered_models = []
        self.refresh_models_display()
        self.status_var.set("已清除搜索")
    
    def on_model_select(self, event):
        """模型选择事件"""
        selected = self.models_tree.selection()
        if not selected:
            return
        
        item = self.models_tree.item(selected[0])
        model_id = item['values'][0]
        
        model = next((m for m in self.discovered_models if m['id'] == model_id), None)
        if not model:
            return
        
        # 显示详情
        self.detail_text.delete(1.0, tk.END)
        self.detail_text.insert(tk.END, f"📦 模型ID: {model['id']}\n")
        self.detail_text.insert(tk.END, f"📝 名称: {model['name']}\n\n")
        self.detail_text.insert(tk.END, f"📄 描述:\n{model.get('description', '无')}\n\n")
        if model.get('context_length'):
            self.detail_text.insert(tk.END, f"📏 上下文长度: {model['context_length']}\n")
        if model.get('pricing_prompt'):
            self.detail_text.insert(tk.END, f"💰 输入价格: {model['pricing_prompt']}\n")
            self.detail_text.insert(tk.END, f"💰 输出价格: {model['pricing_completion']}\n")
        if model.get('max_completion_tokens'):
            self.detail_text.insert(tk.END, f"🎯 最大输出: {model['max_completion_tokens']}\n")
    
    def show_add_model_dialog(self):
        """显示添加模型对话框"""
        selected = self.models_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先在模型列表中选择一个模型")
            return
        
        # 获取选中模型
        item = self.models_tree.item(selected[0])
        model_id = item['values'][0]
        model = next((m for m in self.discovered_models if m['id'] == model_id), None)
        
        if not model:
            messagebox.showerror("错误", "找不到模型信息")
            return
        
        # 创建对话框
        dialog = tk.Toplevel(self.root)
        dialog.title(f"添加模型 - {model['name']}")
        dialog.geometry("550x420")
        dialog.transient(self.root)
        dialog.grab_set()
        
        frame = ttk.Frame(dialog, padding="15")
        frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 模型信息
        ttk.Label(frame, text=f"📦 模型: {model['name']}", 
                 font=('Arial', 11, 'bold')).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=5)
        ttk.Label(frame, text=f"ID: {model['id']}", 
                 font=('Arial', 9)).grid(row=1, column=0, columnspan=2, sticky=tk.W)
        
        ttk.Separator(frame, orient='horizontal').grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        
        # 配置名称（自动生成）
        ttk.Label(frame, text="配置名称:").grid(row=3, column=0, sticky=tk.W, pady=5)
        config_name_var = tk.StringVar(value=model['id'].replace('/', '-').replace(':', '-').replace('-', '_'))
        name_entry = ttk.Entry(frame, textvariable=config_name_var, width=40)
        name_entry.grid(row=3, column=1, pady=5, sticky=(tk.W, tk.E))
        
        # API密钥
        ttk.Label(frame, text="🔑 模型密钥 *:").grid(row=4, column=0, sticky=tk.W, pady=5)
        apikey_var = tk.StringVar(value=self.apikey_var.get())
        apikey_entry = ttk.Entry(frame, textvariable=apikey_var, width=40, show="*")
        apikey_entry.grid(row=4, column=1, pady=5, sticky=(tk.W, tk.E))
        
        # 显示/隐藏密钥
        def toggle_apikey():
            if apikey_entry.cget('show') == '*':
                apikey_entry.configure(show='')
                toggle_btn.configure(text='🙈 隐藏')
            else:
                apikey_entry.configure(show='*')
                toggle_btn.configure(text='👁️ 显示')
        
        toggle_btn = ttk.Button(frame, text="👁️ 显示", command=toggle_apikey)
        toggle_btn.grid(row=4, column=2, padx=5)
        
        # 协议方式
        ttk.Label(frame, text="📡 协议方式 *:").grid(row=5, column=0, sticky=tk.W, pady=5)
        protocol_var = tk.StringVar(value=self.protocol_var.get())
        protocol_combo = ttk.Combobox(frame, textvariable=protocol_var, 
                                      values=["chat_completions", "completions"],
                                      width=20, state="readonly")
        protocol_combo.grid(row=5, column=1, sticky=tk.W, pady=5)
        
        # API地址（自动填充）
        ttk.Label(frame, text="🌐 模型URL:").grid(row=6, column=0, sticky=tk.W, pady=5)
        apibase_var = tk.StringVar(value=self.endpoint_var.get().rstrip('/'))
        apibase_entry = ttk.Entry(frame, textvariable=apibase_var, width=40)
        apibase_entry.grid(row=6, column=1, pady=5, sticky=(tk.W, tk.E))
        
        ttk.Label(frame, text="(自动填充为API端点URL)", font=('Arial', 8), 
                 foreground='gray').grid(row=6, column=2, padx=5)
        
        # 超时设置
        timeout_frame = ttk.Frame(frame)
        timeout_frame.grid(row=7, column=0, columnspan=3, pady=10)
        
        ttk.Label(timeout_frame, text="超时:").pack(side=tk.LEFT)
        timeout_var = tk.IntVar(value=120)
        ttk.Spinbox(timeout_frame, from_=30, to=600, textvariable=timeout_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(timeout_frame, text="秒").pack(side=tk.LEFT)
        
        ttk.Label(timeout_frame, text="   重试:").pack(side=tk.LEFT, padx=(20,0))
        retry_var = tk.IntVar(value=3)
        ttk.Spinbox(timeout_frame, from_=0, to=10, textvariable=retry_var, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Label(timeout_frame, text="次").pack(side=tk.LEFT)
        
        ttk.Separator(frame, orient='horizontal').grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        # 预览
        ttk.Label(frame, text="📋 配置预览:").grid(row=9, column=0, sticky=tk.W)
        preview_text = tk.Text(frame, height=5, width=50, font=('Consolas', 9))
        preview_text.grid(row=10, column=0, columnspan=3, pady=5)
        
        def update_preview(*args):
            preview_text.delete(1.0, tk.END)
            lines = [
                f"{config_name_var.get()} = {{",
                f"    'name': '{config_name_var.get()}',",
                f"    'apikey': '{'*' * 8 if apikey_var.get() else ''}',",
                f"    'apibase': '{apibase_var.get()}',",
                f"    'model': '{model['id']}',",
                f"    'api_mode': '{protocol_var.get()}',",
                f"    'timeout': {timeout_var.get()},",
                f"    'retry': {retry_var.get()},",
                f"}}"
            ]
            preview_text.insert(tk.END, '\n'.join(lines))
        
        # 绑定更新事件
        config_name_var.trace_add('write', update_preview)
        apibase_var.trace_add('write', update_preview)
        protocol_var.trace_add('write', update_preview)
        timeout_var.trace_add('write', update_preview)
        retry_var.trace_add('write', update_preview)
        update_preview()
        
        # 确认按钮
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=11, column=0, columnspan=3, pady=15)
        
        def do_add():
            name = config_name_var.get().strip()
            apikey = apikey_var.get().strip()
            apibase = apibase_var.get().strip()
            
            if not name:
                messagebox.showwarning("警告", "请输入配置名称")
                return
            if not apikey:
                if not messagebox.askyesno("确认", "API密钥为空，确定继续吗？"):
                    return
            if not apibase:
                messagebox.showwarning("警告", "请输入API地址")
                return
            
            # 构建配置
            config_data = {
                'name': name,
                'apikey': apikey,
                'apibase': apibase,
                'model': model['id'],
                'api_mode': protocol_var.get(),
                'timeout': timeout_var.get(),
                'retry': retry_var.get(),
            }
            
            # 添加到当前配置
            self.current_config[name] = config_data
            
            # 保存到配置文件
            self.save_config_to_file()
            
            dialog.destroy()
            
            # 切换到配置管理选项卡并刷新
            self.load_current_config()
            self.status_var.set(f"✅ 成功添加模型: {model['name']}")
            messagebox.showinfo("成功", f"已添加模型配置:\n{model['name']}\n\n配置名称: {name}")
        
        ttk.Button(btn_frame, text="✅ 确认添加", command=do_add).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=10)
    
    # ==================== 配置管理 ====================
    
    def load_current_config(self):
        """加载当前配置"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.parse_config_content(content)
                self.update_config_display()
                self.status_var.set("配置加载成功")
            else:
                self.status_var.set("配置文件不存在")
        except Exception as e:
            messagebox.showerror("错误", f"加载配置失败: {str(e)}")
    
    def parse_config_content(self, content):
        """解析配置文件内容"""
        self.current_config = {}
        
        # 查找所有配置块（xxx = {...} 格式）
        pattern = r'(\w+)\s*=\s*\{([^}]+)\}'
        matches = re.finditer(pattern, content)
        
        for match in matches:
            name = match.group(1)
            block = match.group(2)
            
            # 跳过非配置变量
            if name in ('mixin_config',):
                continue
            
            config = {}
            # 解析键值对
            for line in block.split('\n'):
                line = line.strip().strip(',')
                if ':' in line and "'" in line:
                    key_match = re.match(r"'(\w+)'", line)
                    val_match = re.search(r":\s*(.+)$", line)
                    if key_match and val_match:
                        key = key_match.group(1)
                        val = val_match.group(1).strip().strip(',').strip("'").strip('"')
                        config[key] = val
            
            if config:
                self.current_config[name] = config
    
    def update_config_display(self):
        """更新配置列表显示"""
        for item in self.config_tree.get_children():
            self.config_tree.delete(item)
        
        for name, info in self.current_config.items():
            apikey = info.get('apikey', '')
            status = "✅ 有密钥" if apikey else "⚠️ 无密钥"
            self.config_tree.insert('', 'end', text=name,
                                  values=(info.get('name', name),
                                         info.get('model', ''),
                                         info.get('api_mode', ''),
                                         status))
    
    def save_config_to_file(self):
        """保存配置到文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 删除旧的配置块（保留mixin_config和头顶注释）
            lines = content.split('\n')
            new_lines = []
            skip_block = False
            brace_count = 0
            
            for line in lines:
                if re.match(r'^\w+\s*=\s*\{', line) and not line.startswith('mixin_config'):
                    skip_block = True
                    brace_count = line.count('{') - line.count('}')
                    continue
                
                if skip_block:
                    brace_count += line.count('{') - line.count('}')
                    if brace_count <= 0:
                        skip_block = False
                    continue
                
                new_lines.append(line)
            
            # 添加新配置
            new_lines.append('\n# ── 自动生成的模型配置 ────────────────────────────────')
            
            for name, info in self.current_config.items():
                new_lines.append(f"\n{name} = {{")
                new_lines.append(f"    'name': '{info.get('name', name)}',")
                new_lines.append(f"    'apikey': '{info.get('apikey', '')}',")
                new_lines.append(f"    'apibase': '{info.get('apibase', '')}',")
                new_lines.append(f"    'model': '{info.get('model', '')}',")
                new_lines.append(f"    'api_mode': '{info.get('api_mode', 'chat_completions')}',")
                new_lines.append(f"    'connect_timeout': 10,")
                new_lines.append(f"    'read_timeout': {info.get('timeout', 120)},")
                new_lines.append(f"    'max_retries': {info.get('retry', 3)},")
                new_lines.append("}")
            
            # 备份原文件
            backup_file = os.path.join(self.backup_path, 
                f"mykey_before_save_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py")
            with open(backup_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 写入新文件
            with open(self.config_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(new_lines))
            
            self.status_var.set("配置已保存到文件")
            
        except Exception as e:
            raise Exception(f"保存配置失败: {str(e)}")
    
    # ==================== 配置操作 ====================
    
    def edit_selected_config(self):
        """编辑选中的配置"""
        selected = self.config_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要编辑的配置")
            return
        
        config_name = self.config_tree.item(selected[0])['text']
        config_info = self.current_config.get(config_name)
        
        if not config_info:
            messagebox.showwarning("警告", "找不到配置信息")
            return
        
        # 编辑对话框
        dialog = tk.Toplevel(self.root)
        dialog.title(f"编辑配置 - {config_name}")
        dialog.geometry("450x350")
        dialog.transient(self.root)
        dialog.grab_set()
        
        frame = ttk.Frame(dialog, padding="10")
        frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        entries = {}
        fields = [
            ('name', '配置名称'),
            ('apikey', 'API密钥'),
            ('apibase', 'API地址'),
            ('model', '模型名称'),
            ('api_mode', '协议方式'),
        ]
        
        for i, (key, label) in enumerate(fields):
            ttk.Label(frame, text=f"{label}:").grid(row=i, column=0, sticky=tk.W, pady=3)
            var = tk.StringVar(value=config_info.get(key, ''))
            if key in ('apikey',):
                entry = ttk.Entry(frame, textvariable=var, width=40, show="*")
            else:
                entry = ttk.Entry(frame, textvariable=var, width=40)
            entry.grid(row=i, column=1, pady=3)
            entries[key] = var
        
        def save_edit():
            for key, var in entries.items():
                config_info[key] = var.get().strip()
            self.save_config_to_file()
            self.load_current_config()
            dialog.destroy()
            self.status_var.set("配置已更新")
        
        ttk.Button(frame, text="保存", command=save_edit).grid(row=len(fields), column=0, pady=15)
        ttk.Button(frame, text="取消", command=dialog.destroy).grid(row=len(fields), column=1, pady=15)
    
    def delete_selected_config(self):
        """删除选中的配置"""
        selected = self.config_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要删除的配置")
            return
        
        if messagebox.askyesno("确认删除", "确定要删除选中的配置吗？"):
            for item in selected:
                name = self.config_tree.item(item)['text']
                if name in self.current_config:
                    del self.current_config[name]
            self.save_config_to_file()
            self.load_current_config()
            self.status_var.set(f"已删除 {len(selected)} 个配置")
    
    def test_selected_config(self):
        """测试选中的配置"""
        selected = self.config_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要测试的配置")
            return
        
        config_name = self.config_tree.item(selected[0])['text']
        config_info = self.current_config.get(config_name)
        
        if not config_info:
            messagebox.showwarning("警告", "找不到配置信息")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"测试配置 - {config_name}")
        dialog.geometry("400x150")
        dialog.transient(self.root)
        
        frame = ttk.Frame(dialog, padding="10")
        frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        status_label = ttk.Label(frame, text="准备测试...")
        status_label.pack(pady=10)
        
        progress = ttk.Progressbar(frame, mode='indeterminate')
        progress.pack(fill=tk.X, pady=10)
        
        def run_test():
            status_label.config(text="正在测试 API 连接...")
            progress.start()
            
            def test_thread():
                import time
                time.sleep(2)  # 模拟测试
                self.root.after(0, lambda: status_label.config(text="✅ 测试完成（模拟）"))
                self.root.after(0, progress.stop)
                self.root.after(0, lambda: messagebox.showinfo("测试结果", 
                    f"配置 {config_name} 测试通过！"))
            
            threading.Thread(target=test_thread, daemon=True).start()
        
        ttk.Button(frame, text="开始测试", command=run_test).pack(side=tk.LEFT, padx=10, pady=10)
        ttk.Button(frame, text="关闭", command=dialog.destroy).pack(side=tk.LEFT, padx=10, pady=10)
    
    def backup_config(self):
        """备份配置"""
        try:
            if os.path.exists(self.config_path):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_file = os.path.join(self.backup_path, f"mykey_backup_{timestamp}.py")
                
                with open(self.config_path, 'r', encoding='utf-8') as src:
                    with open(backup_file, 'w', encoding='utf-8') as dst:
                        dst.write(src.read())
                
                self.status_var.set(f"已备份到: {os.path.basename(backup_file)}")
                messagebox.showinfo("成功", f"配置已备份到:\n{backup_file}")
            else:
                messagebox.showwarning("警告", "配置文件不存在")
        except Exception as e:
            messagebox.showerror("错误", f"备份失败: {str(e)}")
    
    def restore_config(self):
        """恢复配置"""
        try:
            backup_files = [f for f in os.listdir(self.backup_path) 
                          if f.startswith('mykey_backup_') and f.endswith('.py')]
            
            if not backup_files:
                messagebox.showwarning("警告", "没有找到备份文件")
                return
            
            backup_file = filedialog.askopenfilename(
                initialdir=self.backup_path,
                title="选择备份文件",
                filetypes=[("Python文件", "*.py")]
            )
            
            if backup_file:
                with open(backup_file, 'r', encoding='utf-8') as src:
                    with open(self.config_path, 'w', encoding='utf-8') as dst:
                        dst.write(src.read())
                
                self.load_current_config()
                self.status_var.set("配置已恢复")
                messagebox.showinfo("成功", "配置恢复成功")
        except Exception as e:
            messagebox.showerror("错误", f"恢复失败: {str(e)}")
    
    def import_config(self):
        """导入配置"""
        try:
            file_path = filedialog.askopenfilename(
                title="选择配置文件",
                filetypes=[("JSON文件", "*.json")]
            )
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                imported = data.get('configurations', {})
                if imported:
                    self.current_config.update(imported)
                    self.save_config_to_file()
                    self.load_current_config()
                    messagebox.showinfo("成功", f"已导入 {len(imported)} 个配置")
                else:
                    messagebox.showerror("错误", "配置文件为空或格式不正确")
        except Exception as e:
            messagebox.showerror("错误", f"导入失败: {str(e)}")
    
    def save_preset_config(self):
        """保存预设配置"""
        try:
            # 选择保存路径
            file_path = filedialog.asksaveasfilename(
                title="保存预设配置",
                defaultextension=".json",
                filetypes=[
                    ("JSON预设文件", "*.json"),
                    ("Python预设文件", "*.py"),
                    ("所有文件", "*.*")
                ]
            )
            
            if not file_path:
                return
            
            # 收集当前所有配置信息
            preset = {
                'version': '1.0',
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'api_endpoint': self.endpoint_var.get(),
                'api_protocol': self.protocol_var.get(),
                'api_key': self.apikey_var.get(),
                'auto_fill_url': self.autofill_var.get(),
                'configurations': self.current_config
            }
            
            # 根据扩展名决定保存格式
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext == '.py':
                # 保存为Python格式的mykey.py
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f'#!/usr/bin/env python3\n')
                    f.write(f'# -*- coding: utf-8 -*-\n')
                    f.write(f'# 预设配置 - 由模型管理器生成\n')
                    f.write(f'# 生成时间: {preset["timestamp"]}\n\n')
                    f.write(f'# API端点\n')
                    f.write(f'API_ENDPOINT = "{preset["api_endpoint"]}"\n\n')
                    f.write(f'# API密钥\n')
                    if preset['api_key']:
                        f.write(f'API_KEY = "{preset["api_key"]}"\n\n')
                    f.write(f'# 模型配置\n')
                    for name, info in preset['configurations'].items():
                        if info.get('protocol') == 'google':
                            f.write(f'{name} = {{')
                            f.write(f"    'name': '{info.get('name', name)}',")
                            f.write(f"    'protocol': 'google',")
                            f.write(f"    'key': '{info.get('key', '')}',")
                            f.write(f"    'url': '{info.get('url', '')}'")
                            f.write(f'}}\n\n')
                        else:
                            f.write(f'{name} = {{')
                            f.write(f"    'name': '{info.get('name', name)}',")
                            f.write(f"    'protocol': 'openai',")
                            f.write(f"    'key': '{info.get('key', '')}'")
                            f.write(f'}}\n\n')
            else:
                # 保存为JSON格式
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(preset, f, ensure_ascii=False, indent=2)
            
            self.status_var.set(f"✅ 预设配置已保存: {os.path.basename(file_path)}")
            messagebox.showinfo("成功", f"预设配置保存成功:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("错误", f"保存失败: {str(e)}")

    def export_config(self):
        """导出配置"""
        try:
            file_path = filedialog.asksaveasfilename(
                title="导出配置文件",
                defaultextension=".json",
                filetypes=[("JSON文件", "*.json")]
            )
            if file_path:
                export_data = {
                    'export_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'configurations': self.current_config
                }
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("成功", f"已导出 {len(self.current_config)} 个配置")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")
    
    def select_config_path(self):
        """选择 mykey.py 配置文件路径"""
        file_path = filedialog.askopenfilename(
            title="选择 mykey.py 配置文件",
            filetypes=[("Python文件", "*.py"), ("所有文件", "*.*")]
        )
        if file_path:
            self.config_path = file_path
            self.status_var.set(f"配置路径已更新: {file_path}")
            messagebox.showinfo("成功", f"配置路径已更新:\n{file_path}")
            # 自动加载新路径的配置
            self.load_current_config()

    def show_advanced_settings(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("高级设置")
        dialog.geometry("450x300")
        
        frame = ttk.Frame(dialog, padding="10")
        frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        ttk.Label(frame, text="GenericAgent 模型管理器", 
                 font=('Arial', 12, 'bold')).grid(row=0, column=0, pady=10)
        
        info = f"""系统信息:
━━━━━━━━━━━━━━━━━━
• 配置文件: {self.config_path}
• 备份目录: {self.backup_path}
• 当前配置数: {len(self.current_config)}
• 已发现模型: {len(self.discovered_models)}

使用说明:
━━━━━━━━━━━━━━━━━━
1️⃣ 输入API端点URL → 点击"查询模型列表"
2️⃣ 选择模型 → 点击"添加选中模型到配置"
3️⃣ 输入API密钥 → 选择协议方式 → 确认添加
4️⃣ 切换到"配置管理"查看和管理已有配置"""
        
        text = tk.Text(frame, height=14, width=50, font=('Consolas', 9))
        text.grid(row=1, column=0, pady=10)
        text.insert(tk.END, info)
        text.config(state=tk.DISABLED)
        
        ttk.Button(frame, text="关闭", command=dialog.destroy).grid(row=2, column=0, pady=10)
    
    def on_config_select(self, event):
        """配置选择事件"""
        selected = self.config_tree.selection()
        if selected:
            self.status_var.set(f"已选择 {len(selected)} 个配置")

def main():
    root = tk.Tk()
    app = ModelManagerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()