#!/usr/bin/env python3
import sys
import os

# 设置路径
sys.path.insert(0, os.path.abspath('src'))

print("正在导入模块...")

# 测试基本导入
try:
    import click
    print(f"✓ click导入成功，版本: {click.__version__}")
except Exception as e:
    print(f"❌ click导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    from click.distributed import CommandSerializer, LocalDistributedExecutor
    print("✓ CommandSerializer导入成功")
except Exception as e:
    print(f"❌ CommandSerializer导入失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("🎉 所有模块导入成功")

# 测试简单序列化
try:
    @click.command()
    @click.option('--name', type=str)
    def test_cmd(name):
        pass
    
    serializer = CommandSerializer()
    params = {'name': 'test'}
    distributed_cmd = serializer.serialize(test_cmd, params)
    print(f"✓ 简单序列化成功: {distributed_cmd}")
    
    # 反序列化
    cmd, deserialized_params = serializer.deserialize(distributed_cmd)
    print(f"✓ 反序列化成功: {deserialized_params}")
    
    print("🎉 简单序列化/反序列化测试通过")

except Exception as e:
    print(f"❌ 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
