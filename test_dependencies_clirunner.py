import click
from click.testing import CliRunner
from click import depends_on, mutually_exclusive, conditional_depend, quantity_depend


@click.command()
@click.option('--username', help='Username')
@click.option('--password', help='Password')
@depends_on('--username', '--password')
def required_demo(username, password):
    """Test required dependency: both username and password must be present together."""
    click.echo(f"Username: {username}, Password: {password}")


@click.command()
@click.option('--email', help='Email address')
@click.option('--phone', help='Phone number')
@mutually_exclusive('--email', '--phone')
def mutually_exclusive_demo(email, phone):
    """Test mutually exclusive dependency: only one of email or phone can be present."""
    if email:
        click.echo(f"Email: {email}")
    elif phone:
        click.echo(f"Phone: {phone}")


@click.command()
@click.option('--method', help='Payment method (credit_card or paypal)')
@click.option('--card-number', help='Credit card number')
@click.option('--paypal-email', help='PayPal email')
@conditional_depend('--method', 'credit_card', '--card-number')
@conditional_depend('--method', 'paypal', '--paypal-email')
def conditional_demo(method, card_number, paypal_email):
    """Test conditional dependency: specific payment method requires corresponding details."""
    if method == 'credit_card':
        click.echo(f"Credit card payment with number: {card_number}")
    elif method == 'paypal':
        click.echo(f"PayPal payment with email: {paypal_email}")


@click.command()
@click.option('--tag', help='Tags to add', multiple=True)
@quantity_depend('--tag', '>=', 2)
def quantity_demo(tag):
    """Test quantity dependency: at least two tags must be provided."""
    click.echo(f"Tags: {', '.join(tag)}")


if __name__ == '__main__':
    runner = CliRunner()
    
    # Test required dependency
    print("=== Testing Required Dependency ===")
    # Case 1: Both parameters present
    result = runner.invoke(required_demo, ['--username', 'user', '--password', 'pass'])
    print(f"Case 1: Both params present - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    else:
        print(f"Error: {result.exception}")
    
    # Case 2: Only username present
    result = runner.invoke(required_demo, ['--username', 'user'])
    print(f"Case 2: Only username - Exit code: {result.exit_code}")
    if result.exit_code != 0:
        print(f"Expected error: {result.exception}")
    
    # Case 3: Only password present
    result = runner.invoke(required_demo, ['--password', 'pass'])
    print(f"Case 3: Only password - Exit code: {result.exit_code}")
    if result.exit_code != 0:
        print(f"Expected error: {result.exception}")
    
    # Case 4: None present (should work since they're optional but dependent)
    result = runner.invoke(required_demo, [])
    print(f"Case 4: None present - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    else:
        print(f"Error: {result.exception}")
    print()

    # Test mutually exclusive dependency
    print("=== Testing Mutually Exclusive Dependency ===")
    # Case 1: Only email
    result = runner.invoke(mutually_exclusive_demo, ['--email', 'user@example.com'])
    print(f"Case 1: Only email - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    
    # Case 2: Only phone
    result = runner.invoke(mutually_exclusive_demo, ['--phone', '1234567890'])
    print(f"Case 2: Only phone - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    
    # Case 3: Both email and phone (should fail)
    result = runner.invoke(mutually_exclusive_demo, ['--email', 'user@example.com', '--phone', '1234567890'])
    print(f"Case 3: Both email and phone - Exit code: {result.exit_code}")
    if result.exit_code != 0:
        print(f"Expected error: {result.exception}")
    
    # Case 4: None present (should work)
    result = runner.invoke(mutually_exclusive_demo, [])
    print(f"Case 4: None present - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    print()

    # Test conditional dependency
    print("=== Testing Conditional Dependency ===")
    # Case 1: Credit card with number (should work)
    result = runner.invoke(conditional_demo, ['--method', 'credit_card', '--card-number', '1234-5678-9012-3456'])
    print(f"Case 1: Credit card with number - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    
    # Case 2: Credit card without number (should fail)
    result = runner.invoke(conditional_demo, ['--method', 'credit_card'])
    print(f"Case 2: Credit card without number - Exit code: {result.exit_code}")
    if result.exit_code != 0:
        print(f"Expected error: {result.exception}")
    
    # Case 3: PayPal with email (should work)
    result = runner.invoke(conditional_demo, ['--method', 'paypal', '--paypal-email', 'user@example.com'])
    print(f"Case 3: PayPal with email - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    
    # Case 4: PayPal without email (should fail)
    result = runner.invoke(conditional_demo, ['--method', 'paypal'])
    print(f"Case 4: PayPal without email - Exit code: {result.exit_code}")
    if result.exit_code != 0:
        print(f"Expected error: {result.exception}")
    
    # Case 5: No method (should work)
    result = runner.invoke(conditional_demo, [])
    print(f"Case 5: No method - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    print()

    # Test quantity dependency
    print("=== Testing Quantity Dependency ===")
    # Case 1: Two tags (should work)
    result = runner.invoke(quantity_demo, ['--tag', 'python', '--tag', 'click'])
    print(f"Case 1: Two tags - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    
    # Case 2: One tag (should fail)
    result = runner.invoke(quantity_demo, ['--tag', 'python'])
    print(f"Case 2: One tag - Exit code: {result.exit_code}")
    if result.exit_code != 0:
        print(f"Expected error: {result.exception}")
    
    # Case 3: Three tags (should work)
    result = runner.invoke(quantity_demo, ['--tag', 'python', '--tag', 'click', '--tag', 'dependency'])
    print(f"Case 3: Three tags - Exit code: {result.exit_code}")
    if result.exit_code == 0:
        print(f"Output: {result.output.strip()}")
    
    # Case 4: No tags (should fail)
    result = runner.invoke(quantity_demo, [])
    print(f"Case 4: No tags - Exit code: {result.exit_code}")
    if result.exit_code != 0:
        print(f"Expected error: {result.exception}")
