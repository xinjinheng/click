import sys
import os

# Add the src directory to the Python path
sys.path.insert(0, os.path.abspath('src'))

import click
from click.testing import CliRunner


# Test basic Click functionality
@click.command()
@click.option('--name', help='Name')
def hello(name):
    click.echo(f"Hello, {name}!")


if __name__ == '__main__':
    runner = CliRunner()
    result = runner.invoke(hello, ['--name', 'World'])
    print(f"Exit code: {result.exit_code}")
    print(f"Output: {result.output.strip()}")
    if result.exception:
        print(f"Exception: {result.exception}")
        import traceback
        traceback.print_exc()
