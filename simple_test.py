import sys
sys.path.insert(0, 'src')

import click

print("Testing Click dependency decorators...")

# Test if decorators are available
try:
    from click import depends_on, mutually_exclusive, conditional_depend, quantity_depend
    print("✓ All dependency decorators imported successfully!")
except ImportError as e:
    print(f"✗ Failed to import decorators: {e}")
    sys.exit(1)

# Test required dependency
@click.command()
@click.option('--name')
@click.option('--age')
@depends_on('name', 'age')
def test_required(name, age):
    print(f"Required test passed: {name}, {age}")

# Test mutually exclusive
@click.command()
@click.option('--foo')
@click.option('--bar')
@mutually_exclusive('foo', 'bar')
def test_exclusive(foo, bar):
    print(f"Exclusive test passed: {foo or bar}")

# Test conditional
@click.command()
@click.option('--action')
@click.option('--resource')
@conditional_depend('action', 'create', 'resource', None)
def test_conditional(action, resource):
    print(f"Conditional test passed: {action}, {resource}")

# Test quantity
@click.command()
@click.option('-v', count=True)
@quantity_depend('v', '>=', 1)
def test_quantity(v):
    print(f"Quantity test passed: {v}")

print("\nAll tests created successfully!")
