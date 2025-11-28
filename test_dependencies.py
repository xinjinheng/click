import click

@click.command()
@click.option('--name', help='Your name')
@click.option('--age', help='Your age')
@click.depends_on('name', 'age')
def required_demo(name, age):
    """Demo of required dependencies"""
    click.echo(f"Hello {name}, you are {age} years old!")

@click.command()
@click.option('--foo', help='Option foo')
@click.option('--bar', help='Option bar')
@click.mutually_exclusive('foo', 'bar')
def mutually_exclusive_demo(foo, bar):
    """Demo of mutually exclusive options"""
    if foo:
        click.echo(f"Foo: {foo}")
    elif bar:
        click.echo(f"Bar: {bar}")

@click.command()
@click.option('--action', type=click.Choice(['create', 'delete']))
@click.option('--resource', help='Resource to create/delete')
@click.conditional_depend('action', 'create', 'resource', None)
@click.conditional_depend('action', 'delete', 'resource', None)
def conditional_demo(action, resource):
    """Demo of conditional dependencies"""
    click.echo(f"Action: {action}, Resource: {resource}")

@click.command()
@click.option('--verbose', '-v', count=True)
@click.quantity_depend('verbose', '>=', 1)
def quantity_demo(verbose):
    """Demo of quantity dependencies"""
    click.echo(f"Verbosity level: {verbose}")

if __name__ == '__main__':
    # Test required dependencies
    click.echo("Testing required dependencies...")
    try:
        required_demo.main(['--name', 'John'], standalone_mode=False)
    except click.MissingParameter as e:
        click.echo(f"MissingParameter: {e}")
    
    # Test mutually exclusive
    click.echo("\nTesting mutually exclusive...")
    try:
        mutually_exclusive_demo.main(['--foo', 'x', '--bar', 'y'], standalone_mode=False)
    except click.BadParameter as e:
        click.echo(f"BadParameter: {e}")
    
    # Test conditional
    click.echo("\nTesting conditional...")
    try:
        conditional_demo.main(['--action', 'create'], standalone_mode=False)
    except click.MissingParameter as e:
        click.echo(f"MissingParameter: {e}")
    
    # Test quantity
    click.echo("\nTesting quantity...")
    try:
        quantity_demo.main([], standalone_mode=False)
    except click.BadParameter as e:
        click.echo(f"BadParameter: {e}")