# GA Model Manager

GenericAgent 模型管理器 — 自动拉取模型列表并写入 `mykey.py` 配置文件的 GUI 工具。

## 痛点

GenericAgent 的 `mykey.py` 需要手动添加模型配置（名称、API Key、API Base、协议等），操作繁琐且易错。当模型列表频繁更新时效率极低。

## 功能

- **模型发现** — 输入 API 端点 URL，自动查询可用模型列表（支持 OpenAI、智谱、DeepSeek、Anthropic 等）
- **一键添加** — 选中模型，填入 API Key，自动生成配置块并写入 `mykey.py`
- **配置管理** — 浏览、编辑、删除、备份、恢复、导入/导出已有配置
- **搜索过滤** — 快速搜索模型列表
- **配置预览** — 添加前实时预览生成的配置块

## 截图

| 模型发现 | 配置管理 |
|:---:|:---:|
| ![发现页](assets/screenshot_discover.png) | ![配置页](assets/screenshot_config.png) |

## 使用

```bash
python model_manager_gui.py
```

或下载预编译的 `GA大模型管理器.exe` 直接运行。

### 编译为 exe

```bash
pip install pyinstaller
build_exe.bat
```

## 文件结构

```
├── model_manager_gui.py    # 主程序（GUI）
├── config_manager.py       # 配置读写/备份
├── model_discovery.py      # 模型发现（API）
├── utils.py                # 工具函数
├── diagnose.py             # 诊断脚本
├── build_exe.bat           # PyInstaller 编译脚本
└── README.md
```

## 依赖

- Python 3.7+
- requests
- tkinter（Python 内置）
