import click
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
    # Test required dependency - should fail if only one parameter is present
    print("Testing required dependency:")
    print("Scenario 1: Both parameters present")
    try:
        required_demo(['--username', 'user', '--password', 'pass'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()

    print("Scenario 2: Only username present")
    try:
        required_demo(['--username', 'user'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()

    # Test mutually exclusive dependency - should fail if both are present
    print("Testing mutually exclusive dependency:")
    print("Scenario 1: Only email present")
    try:
        mutually_exclusive_demo(['--email', 'user@example.com'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()

    print("Scenario 2: Both email and phone present")
    try:
        mutually_exclusive_demo(['--email', 'user@example.com', '--phone', '1234567890'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()

    # Test conditional dependency
    print("Testing conditional dependency:")
    print("Scenario 1: Credit card with card number")
    try:
        conditional_demo(['--method', 'credit_card', '--card-number', '1234-5678-9012-3456'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()

    print("Scenario 2: Credit card without card number")
    try:
        conditional_demo(['--method', 'credit_card'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()

    # Test quantity dependency
    print("Testing quantity dependency:")
    print("Scenario 1: Two tags provided")
    try:
        quantity_demo(['--tag', 'python', '--tag', 'click'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()

    print("Scenario 2: Only one tag provided")
    try:
        quantity_demo(['--tag', 'python'])
    except click.ClickException as e:
        print(f"Error: {e}")
    print()
