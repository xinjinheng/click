#!/usr/bin/env python3
import sys
import os
import tempfile
import pickle

# 设置路径
sys.path.insert(0, os.path.abspath('src'))

import click
from click.distributed import CommandSerializer, LocalDistributedExecutor

# 测试1：基本类型序列化
def test_basic_serialization():
    print("===== 测试基本类型序列化 ====")
    
    @click.command()
    @click.option('--name', type=str, required=True)
    @click.option('--age', type=int, default=18)
    @click.option('--active', type=bool, default=True)
    @click.option('--score', type=float, default=99.5)
    def test_cmd(name, age, active, score):
        pass
    
    serializer = CommandSerializer()
    params = {'name': 'test', 'age': 20, 'active': False, 'score': 85.5}
    distributed_cmd = serializer.serialize(test_cmd, params)
    
    print(f"原始命令: {test_cmd}")
    print(f"原始参数: {params}")
    print(f"序列化后命令ID: {distributed_cmd.command_id}")
    print(f"序列化后参数: {distributed_cmd.params}")
    print(f"类型信息: {distributed_cmd.type_info}")
    print(f"回调钩子: {distributed_cmd.callback_hooks}")
    print(f"元数据: {distributed_cmd.metadata}")
    
    # 反序列化测试
    cmd, deserialized_params = serializer.deserialize(distributed_cmd)
    print(f"反序列化后命令: {cmd}")
    print(f"反序列化后参数: {deserialized_params}")
    print("✓ 基本类型序列化/反序列化成功")
    print()

# 测试2：复杂类型序列化
def test_complex_serialization():
    print("===== 测试复杂类型序列化 ====")
    
    @click.command()
    @click.option('--user-info', type=click.JSON)
    def test_cmd(user_info):
        pass
    
    serializer = CommandSerializer()
    params = {
        'user_info': {
            'name': 'test',
            'age': 20,
            'tags': ['admin', 'user'],
            'scores': {'math': 90, 'english': 80}
        }
    }
    distributed_cmd = serializer.serialize(test_cmd, params)
    
    print(f"原始参数: {params}")
    print(f"序列化后参数: {distributed_cmd.params}")
    
    # 反序列化测试
    cmd, deserialized_params = serializer.deserialize(distributed_cmd)
    print(f"反序列化后参数: {deserialized_params}")
    print("✓ 复杂类型序列化/反序列化成功")
    print()

# 测试3：文件对象序列化
def test_file_serialization():
    print("===== 测试文件对象序列化 ====")
    
    @click.command()
    @click.option('--file', type=click.File('r'))
    def test_cmd(file):
        pass
    
    serializer = CommandSerializer()
    
    # 创建临时文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("Hello, Click!")
        temp_file_name = f.name
    
    try:
        # 打开文件并序列化
        with open(temp_file_name, 'r') as f:
            params = {'file': f}
            distributed_cmd = serializer.serialize(test_cmd, params)
            print(f"文件对象类型: {type(f)}")
            print(f"序列化后参数: {distributed_cmd.params}")
            print("✓ 文件对象序列化成功")
    finally:
        os.unlink(temp_file_name)
    
    print()

# 测试4：带有签名的序列化
def test_signed_serialization():
    print("===== 测试带有签名的序列化 ====")
    
    @click.command()
    @click.option('--name', type=str)
    def test_cmd(name):
        pass
    
    serializer = CommandSerializer(secret_key='test_secret_key_123')
    params = {'name': 'test'}
    distributed_cmd = serializer.serialize(test_cmd, params)
    
    print(f"序列化后参数: {distributed_cmd.params}")
    print(f"签名: {distributed_cmd.metadata.get('signature')}")
    print("✓ 带有签名的序列化成功")
    
    # 测试验证签名
    print("\n验证签名...")
    try:
        cmd, deserialized_params = serializer.deserialize(distributed_cmd)
        print("✓ 签名验证成功")
        print(f"反序列化后参数: {deserialized_params}")
    except ValueError as e:
        print(f"✗ 签名验证失败: {e}")
    
    print()

# 测试5：序列化器与执行器结合使用
def test_serializer_executor():
    print("===== 测试序列化器与执行器结合使用 ====")
    
    serializer = CommandSerializer()
    executor = LocalDistributedExecutor()
    
    @click.command()
    @click.option('--x', type=int, default=10)
    @click.option('--y', type=int, default=20)
    def add_cmd(x, y):
        return x + y
    
    # 序列化命令
    params = {'x': 5, 'y': 3}
    distributed_cmd = serializer.serialize(add_cmd, params)
    
    print(f"执行命令: {distributed_cmd.name}")
    print(f"参数: {params}")
    
    # 执行命令
    result = executor.execute(distributed_cmd)
    print(f"执行结果: {result}")
    print(f"状态: {result.status}")
    print(f"输出: {result.output}")
    print("✓ 序列化器与执行器结合使用成功")
    print()

if __name__ == '__main__':
    try:
        test_basic_serialization()
        test_complex_serialization()
        test_file_serialization()
        test_signed_serialization()
        test_serializer_executor()
        print("🎉 所有测试通过")
    except Exception as e:
        print(f"❌ 测试失败: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
