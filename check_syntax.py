import ast
import sys
import os

# 检查distributed.py文件的语法
distributed_py_path = os.path.join('src', 'click', 'distributed.py')

print(f"检查文件: {distributed_py_path}")

with open(distributed_py_path, 'r', encoding='utf-8') as f:
    content = f.read()

try:
    ast.parse(content)
    print("✓ 语法检查通过")
    sys.exit(0)
except SyntaxError as e:
    print(f"❌ 语法错误: {e}")
    print(f"行号: {e.lineno}")
    print(f"偏移量: {e.offset}")
    print(f"文本: {e.text}")
    sys.exit(1)
