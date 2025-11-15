import sys
import os
import traceback

# 设置路径
sys.path.insert(0, os.path.abspath('src'))

print("正在导入 click...")
try:
    import click
    print("导入成功!")
    print(f"Click 版本: {click.__version__}")
except Exception as e:
    print(f"导入失败: {type(e).__name__}: {e}")
    traceback.print_exc()
    sys.exit(1)
