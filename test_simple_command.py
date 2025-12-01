import click

@click.command()
def hello():
    """Hello World command"""
    click.echo("Hello World!")

if __name__ == "__main__":
    hello()