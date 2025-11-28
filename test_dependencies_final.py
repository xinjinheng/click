#!/usr/bin/env python3
import sys
sys.path.insert(0, 'src')

import click
from click.testing import CliRunner
from click import depends_on, mutually_exclusive, conditional_depend, quantity_depend


# Test 1: Required Dependency
@click.command()
@click.option('--username', help='Username')
@click.option('--password', help='Password')
@depends_on('username', 'password')
def required_demo(username, password):
    """Test required dependency: both username and password must be present together."""
    return f"Login successful: {username}"


# Test 2: Mutually Exclusive Dependency
@click.command()
@click.option('--email', help='Email address')
@click.option('--phone', help='Phone number')
@mutually_exclusive('email', 'phone')
def mutually_exclusive_demo(email, phone):
    """Test mutually exclusive dependency: only one of email or phone can be present."""
    return f"Contact: {email or phone}"


# Test 3: Conditional Dependency
@click.command()
@click.option('--method', help='Payment method (credit_card or paypal)')
@click.option('--card-number', help='Credit card number')
@click.option('--paypal-email', help='PayPal email')
@conditional_depend('method', 'credit_card', 'card-number')
@conditional_depend('method', 'paypal', 'paypal-email')
def conditional_demo(method, card_number, paypal_email):
    """Test conditional dependency: specific payment method requires corresponding details."""
    return f"Payment method: {method}"


# Test 4: Quantity Dependency
@click.command()
@click.option('--tag', help='Tags to add', multiple=True)
@quantity_depend('tag', '>=', 2)
def quantity_demo(tag):
    """Test quantity dependency: at least two tags must be provided."""
    return f"Tags: {', '.join(tag)}"


if __name__ == '__main__':
    runner = CliRunner()
    
    print("=== Testing Click Dependency Management Features ===\n")
    
    # Test Required Dependency
    print("1. Testing Required Dependency:")
    
    # Case 1: Both parameters present (should pass)
    result = runner.invoke(required_demo, ['--username', 'john', '--password', 'secret'])
    print(f"   Both params present: {'✓ Passed' if result.exit_code == 0 else '✗ Failed'}")
    if result.exit_code == 0:
        print(f"   Output: {result.output.strip()}")
    
    # Case 2: Only username present (should fail)
    result = runner.invoke(required_demo, ['--username', 'john'])
    print(f"   Only username: {'✓ Failed as expected' if result.exit_code != 0 else '✗ Unexpectedly passed'}")
    if result.exit_code != 0:
        print(f"   Error: {result.exception}")
    
    print()
    
    # Test Mutually Exclusive Dependency
    print("2. Testing Mutually Exclusive Dependency:")
    
    # Case 1: Only email present (should pass)
    result = runner.invoke(mutually_exclusive_demo, ['--email', 'john@example.com'])
    print(f"   Only email: {'✓ Passed' if result.exit_code == 0 else '✗ Failed'}")
    if result.exit_code == 0:
        print(f"   Output: {result.output.strip()}")
    
    # Case 2: Both email and phone present (should fail)
    result = runner.invoke(mutually_exclusive_demo, ['--email', 'john@example.com', '--phone', '1234567890'])
    print(f"   Both email and phone: {'✓ Failed as expected' if result.exit_code != 0 else '✗ Unexpectedly passed'}")
    if result.exit_code != 0:
        print(f"   Error: {result.exception}")
    
    print()
    
    # Test Conditional Dependency
    print("3. Testing Conditional Dependency:")
    
    # Case 1: Credit card with card number (should pass)
    result = runner.invoke(conditional_demo, ['--method', 'credit_card', '--card-number', '1234-5678-9012-3456'])
    print(f"   Credit card with number: {'✓ Passed' if result.exit_code == 0 else '✗ Failed'}")
    if result.exit_code == 0:
        print(f"   Output: {result.output.strip()}")
    
    # Case 2: Credit card without card number (should fail)
    result = runner.invoke(conditional_demo, ['--method', 'credit_card'])
    print(f"   Credit card without number: {'✓ Failed as expected' if result.exit_code != 0 else '✗ Unexpectedly passed'}")
    if result.exit_code != 0:
        print(f"   Error: {result.exception}")
    
    print()
    
    # Test Quantity Dependency
    print("4. Testing Quantity Dependency:")
    
    # Case 1: Two tags provided (should pass)
    result = runner.invoke(quantity_demo, ['--tag', 'python', '--tag', 'click'])
    print(f"   Two tags: {'✓ Passed' if result.exit_code == 0 else '✗ Failed'}")
    if result.exit_code == 0:
        print(f"   Output: {result.output.strip()}")
    
    # Case 2: One tag provided (should fail)
    result = runner.invoke(quantity_demo, ['--tag', 'python'])
    print(f"   One tag: {'✓ Failed as expected' if result.exit_code != 0 else '✗ Unexpectedly passed'}")
    if result.exit_code != 0:
        print(f"   Error: {result.exception}")
    
    print("\n=== All tests completed ===")
