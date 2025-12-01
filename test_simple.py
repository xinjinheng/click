import click

@click.command()
def test():
    click.echo('Hello, World!')

if __name__ == '__main__':
    test()