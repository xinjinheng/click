#!/usr/bin/env python3
"""Example showing advanced Click features: dynamic dependencies, extended types, and distributed commands."""

import click
from click import BadParameter

# Example 1: Dynamic Subcommand Dependencies
@click.group()
def cli():
    pass

@click.command(depends_on=[], excludes=["start", "stop"])
def init():
    """Initialize the application."""
    click.echo("Initializing application...")
    click.echo("Application initialized successfully!")

@click.command(depends_on=["init"], excludes=["init"])
def start():
    """Start the application."""
    click.echo("Starting application...")
    click.echo("Application started successfully!")

@click.command(depends_on=["init"], excludes=["init"])
def stop():
    """Stop the application."""
    click.echo("Stopping application...")
    click.echo("Application stopped successfully!")

@click.command(depends_on=["init"], excludes=["init"])
def status():
    """Check application status."""
    click.echo("Application status: running")

# Dynamic dependency callback
def check_config(ctx, cmd):
    """Dynamic dependency callback that checks if config exists."""
    import os
    if not os.path.exists("config.json"):
        return ["init"]
    return []

@click.command(dynamic_depends=check_config)
def run():
    """Run the application (dynamically depends on init if config not found)."""
    click.echo("Running application...")

cli.add_command(init)
cli.add_command(start)
cli.add_command(stop)
cli.add_command(status)
cli.add_command(run)


# Example 2: Extended Type System
# Requires pydantic: pip install pydantic

try:
    from pydantic import BaseModel
    
    class UserModel(BaseModel):
        username: str
        email: str
        age: int
    
    @click.command()
    @click.option("--user", type=click.PydanticType(UserModel))
    def create_user(user):
        """Create a user using Pydantic model."""
        click.echo(f"Creating user: {user.username}")
        click.echo(f"Email: {user.email}")
        click.echo(f"Age: {user.age}")
        
    cli.add_command(create_user)
except ImportError:
    pass


# Example 3: Distributed Commands
@click.command()
def distribute_example():
    """Example of distributed command execution."""
    # Create a command serializer
    serializer = click.CommandSerializer()
    
    # Create a distributed executor
    executor = click.LocalDistributedExecutor()
    
    # Serialize the status command
    status_cmd = serializer.serialize(status, {})
    click.echo(f"Serialized command: {status_cmd.name} (ID: {status_cmd.command_id})")
    
    # Execute the command distributedly (locally in this case)
    result = executor.execute(status_cmd)
    click.echo(f"Execution result: {result.status.value}")
    click.echo(f"Output: {result.output}")
    click.echo(f"Return code: {result.return_code}")
    
    # Execute multiple commands in parallel
    commands = [serializer.serialize(cmd, {}) for cmd in [status, status, status]]
    results = executor.execute_parallel(commands)
    for i, res in enumerate(results):
        click.echo(f"Parallel execution {i+1}: {res.status.value}")

cli.add_command(distribute_example)


if __name__ == "__main__":
    cli()
