import sys
import os

# 添加 src 目录到系统路径
sys.path.insert(0, os.path.abspath('src'))

print("开始最小测试")

try:
    from click.core import Command
    print("✓ 成功导入 Command 类")
except Exception as e:
    print(f"✗ 导入 Command 类失败: {e}")
    sys.exit(1)

try:
    from click.distributed import CommandSerializer
    print("✓ 成功导入 CommandSerializer 类")
except Exception as e:
    print(f"✗ 导入 CommandSerializer 类失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("所有导入成功！")
