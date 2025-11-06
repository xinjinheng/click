#!/usr/bin/env python3
"""Example demonstrating Click extensions."""

import click
import os
import tempfile
import shutil


# Example 1: Context-aware validation
@click.command()
@click.context_aware_option(
    '--log-level', 
    type=click.Choice(['debug', 'info', 'warning', 'error']),
    help='Log level'
)
@click.context_aware_argument(
    'file_path', 
    type=click.Path(exists=True),
    help='Path to file'
)
def example1(log_level, file_path):
    """Example 1: Context-aware validation."""
    click.echo(f"Log level: {log_level}")
    click.echo(f"File path: {file_path}")


# Example 2: Trackable command
@click.trackable_command()
def example2():
    """Example 2: Trackable command."""
    click.echo("Executing example 2...")
    # Register a reverse operation
    ctx = click.get_current_context()
    ctx.obj['session'].register_reverse_operation(lambda: click.echo("Reversing example 2..."))
    return "Example 2 result"


# Example 3: Natural language command
@click.natural_language_command()
@click.nl_parameter('--input-file', type=click.Path(exists=True), help='Input file')
@click.nl_parameter('--output-file', type=click.Path(), help='Output file')
def example3(input_file, output_file):
    """Example 3: Natural language command."""
    click.echo(f"Input file: {input_file}")
    click.echo(f"Output file: {output_file}")


# Example 4: Cross-environment command
@click.cross_env_command()
@click.env_adapted_option('--permissions', type=str, help='File permissions')
def example4(permissions):
    """Example 4: Cross-environment command."""
    click.echo(f"Permissions: {permissions}")


# Example 5: Secure command
@click.secure_command()
@click.option('--delete', type=click.Path(), help='File to delete')
def example5(delete):
    """Example 5: Secure command."""
    click.echo(f"Deleting: {delete}")


# Example group
@click.group()
def cli():
    """Click extensions demo."""
    pass


# Add all examples to the group
cli.add_command(example1)
cli.add_command(example2)
cli.add_command(example3)
cli.add_command(example4)
cli.add_command(example5)

# Add extension commands
cli.add_command(click.revert_command())
cli.add_command(click.sessions_command())
cli.add_command(click.nlp_parse_command())
cli.add_command(click.run_env_command())
cli.add_command(click.security_analyze_command())


if __name__ == '__main__':
    # Create a temporary file for testing
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write('Test content')
        temp_file = f.name

    try:
        click.echo("=== Click Extensions Demo ===")
        click.echo()

        # Example 1: Context-aware validation
        click.echo("1. Testing Context-aware Validation:")
        click.echo("   Command: python extension_demo.py example1 --log-level debug non_existent_file.txt")
        click.echo()

        # Example 2: Trackable command
        click.echo("2. Testing Trackable Command:")
        click.echo("   Command: python extension_demo.py example2")
        click.echo("   Then: python extension_demo.py revert")
        click.echo()

        # Example 3: Natural language
        click.echo("3. Testing Natural Language Command:")
        click.echo("   Command: python extension_demo.py nlp-parse 'process input.txt and save to output.txt'")
        click.echo()

        # Example 4: Cross-environment
        click.echo("4. Testing Cross-environment Command:")
        click.echo("   Command: python extension_demo.py example4 --permissions 755")
        click.echo()

        # Example 5: Secure command
        click.echo("5. Testing Secure Command:")
        click.echo("   Command: python extension_demo.py example5 --delete '*.txt'")
        click.echo()

        # Example 6: Security analysis
        click.echo("6. Testing Security Analysis:")
        click.echo("   Command: python extension_demo.py security-analyze 'rm -rf /tmp/*'")
        click.echo()

    finally:
        # Clean up
        if os.path.exists(temp_file):
            os.unlink(temp_file)
