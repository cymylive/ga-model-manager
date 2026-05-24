
import sys
import traceback
import tkinter as tk
from tkinter import ttk

print("开始诊断...")

try:
    print("1. 导入tkinter...")
    root = tk.Tk()
    root.title("诊断测试")
    print("2. Tkinter初始化成功")
    
    # 检查类
    sys.path.insert(0, r"D:\AI工作台\Generic模型拉取")
    from model_manager_gui import ModelManagerGUI
    print("3. ModelManagerGUI导入成功")
    
    # 检查方法
    methods = ['search_models', 'clear_search', 'refresh_models_display']
    for m in methods:
        if hasattr(ModelManagerGUI, m):
            print(f"4. {m} 方法存在")
        else:
            print(f"4. ❌ {m} 方法缺失")
    
    print("5. 诊断完成，程序正常")
    root.destroy()
    
except Exception as e:
    print(f"❌ 错误: {e}")
    traceback.print_exc()
    input("按回车键退出...")
