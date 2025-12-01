import click
from click.testing import CliRunner

@click.command()
@click.handle_exceptions(output_format='verbose')
def test():
    raise Exception('Test exception')

if __name__ == '__main__':
    runner = CliRunner()
    result = runner.invoke(test)
    print(result.output)