import click
from click.testing import CliRunner

# 测试异常处理装饰器的基本功能
@click.command()
@click.handle_exceptions()
def test_basic():
    raise Exception('Test exception')

# 测试异常处理装饰器的output_format参数
@click.command()
@click.handle_exceptions(output_format='verbose')
def test_verbose_output():
    raise Exception('Test exception')

# 测试异常处理装饰器的recovery_strategy参数
@click.command()
@click.handle_exceptions(recovery_strategy='fallback')
def test_fallback_recovery():
    raise Exception('Test exception')

if __name__ == '__main__':
    runner = CliRunner()
    
    # 测试基本功能
    print('Testing basic exception handling...')
    result = runner.invoke(test_basic)
    print(f'Exit code: {result.exit_code}')
    print(f'Output: {result.output}')
    
    # 测试详细输出格式
    print('\nTesting verbose output format...')
    result = runner.invoke(test_verbose_output)
    print(f'Exit code: {result.exit_code}')
    print(f'Output: {result.output}')
    
    # 测试降级恢复策略
    print('\nTesting fallback recovery strategy...')
    result = runner.invoke(test_fallback_recovery)
    print(f'Exit code: {result.exit_code}')
    print(f'Output: {result.output}')