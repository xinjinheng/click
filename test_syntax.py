#!/usr/bin/env python3
import ast
import os

# 检查core.py的语法
core_path = os.path.join('src', 'click', 'core.py')
try:
    with open(core_path, 'r', encoding='utf-8') as f:
        content = f.read()
    ast.parse(content)
    print(f"✅ {core_path} 语法正确")
except SyntaxError as e:
    print(f"❌ {core_path} 语法错误: {e}")
    exit(1)

# 检查decorators.py的语法
decorators_path = os.path.join('src', 'click', 'decorators.py')
try:
    with open(decorators_path, 'r', encoding='utf-8') as f:
        content = f.read()
    ast.parse(content)
    print(f"✅ {decorators_path} 语法正确")
except SyntaxError as e:
    print(f"❌ {decorators_path} 语法错误: {e}")
    exit(1)

# 检查distributed.py的语法
distributed_path = os.path.join('src', 'click', 'distributed.py')
try:
    with open(distributed_path, 'r', encoding='utf-8') as f:
        content = f.read()
    ast.parse(content)
    print(f"✅ {distributed_path} 语法正确")
except SyntaxError as e:
    print(f"❌ {distributed_path} 语法错误: {e}")
    print(f"行号: {e.lineno}")
    print(f"偏移量: {e.offset}")
    print(f"文本: {e.text}")
    exit(1)

print("🎉 所有文件语法检查通过")
