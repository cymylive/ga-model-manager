@echo off
pyinstaller --onefile --windowed --name "模型管理器" --distpath "D:\AI工作台\Generic模型拉取\dist" --workpath "D:\AI工作台\Generic模型拉取\build" --specpath "D:\AI工作台\Generic模型拉取" "D:\AI工作台\Generic模型拉取\model_manager_gui.py"
pause
