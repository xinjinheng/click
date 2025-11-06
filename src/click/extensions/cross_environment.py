"""Cross-environment command adaptation and fault tolerance framework."""

import os
import sys
import platform
import subprocess
import typing as t
from pathlib import Path

from click.core import Context, Command
from click.utils import echo, style


class EnvironmentAdapter:
    """Adapter for running commands in different environments."""

    def __init__(self):
        self._command_mappings = {}  # (source_env, command) -> (target_env, adapted_command)
        self._path_converters = {}  # source_env -> path_converter_func
        self._env_detect_funcs = []

    def detect_environment(self) -> str:
        """Detect the current environment."""
        # Basic environment detection
        system = platform.system().lower()
        if system == 'windows':
            return 'windows'
        elif system == 'darwin':
            return 'macos'
        elif system == 'linux':
            return 'linux'
        else:
            return 'unknown'

    def add_env_detect_func(self, func: t.Callable[[], str]):
        """Add a custom environment detection function."""
        self._env_detect_funcs.append(func)

    def add_command_mapping(self, source_env: str, command: str, target_env: str, adapted_command: str):
        """Add a command mapping between environments."""
        key = (source_env, command)
        self._command_mappings[key] = (target_env, adapted_command)

    def add_path_converter(self, env: str, converter: t.Callable[[str], str]):
        """Add a path converter for an environment."""
        self._path_converters[env] = converter

    def adapt_command(self, command: str, current_env: t.Optional[str] = None) -> str:
        """Adapt a command to the current environment."""
        if current_env is None:
            current_env = self.detect_environment()

        # Check if there's a direct mapping
        mapping_key = (current_env, command.split()[0])
        if mapping_key in self._command_mappings:
            target_env, adapted_cmd = self._command_mappings[mapping_key]
            # Replace the command name but keep arguments
            args = command.split()[1:]
            return f"{adapted_cmd} {' '.join(args)}"

        # Fallback: try to adapt path arguments
        adapted_args = []
        for arg in command.split():
            if Path(arg).exists() or arg.startswith(('.', '/', '\\')):
                # This looks like a path
                converter = self._path_converters.get(current_env)
                if converter:
                    adapted_args.append(converter(arg))
                else:
                    adapted_args.append(arg)
            else:
                adapted_args.append(arg)

        return ' '.join(adapted_args)

    def execute_with_fallback(self, command: str, fallbacks: list[str] = None) -> tuple[int, str, str]:
        """Execute command with fallback options."""
        fallbacks = fallbacks or []
        all_commands = [command] + fallbacks

        for cmd in all_commands:
            try:
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if result.returncode == 0:
                    return result.returncode, result.stdout, result.stderr
            except Exception as e:
                echo(style(f"Warning: Command failed: {e}", fg="yellow"), err=True)

        # All commands failed
        return 1, "", "All commands failed"


class FaultToleranceManager:
    """Manager for fault tolerance execution."""

    def __init__(self):
        self._retry_policies = {}  # command_name -> retry_policy
        self._fallback_strategies = {}  # command_name -> fallback_func

    def add_retry_policy(self, command_name: str, max_retries: int = 3, delay: float = 1.0):
        """Add a retry policy for a command."""
        self._retry_policies[command_name] = {'max_retries': max_retries, 'delay': delay}

    def add_fallback_strategy(self, command_name: str, fallback_func: t.Callable):
        """Add a fallback strategy for a command."""
        self._fallback_strategies[command_name] = fallback_func

    def execute_with_retry(self, func: t.Callable, command_name: str = None) -> t.Any:
        """Execute function with retry policy."""
        if command_name is None or command_name not in self._retry_policies:
            return func()

        policy = self._retry_policies[command_name]
        max_retries = policy['max_retries']
        delay = policy['delay']

        for attempt in range(max_retries + 1):
            try:
                return func()
            except Exception as e:
                if attempt == max_retries:
                    raise
                echo(style(f"Retrying {command_name}... Attempt {attempt + 1}/{max_retries}", fg="yellow"), err=True)
                import time
                time.sleep(delay)

        return None


# Create default instances
default_env_adapter = EnvironmentAdapter()
default_ft_manager = FaultToleranceManager()

# Register default command mappings
default_env_adapter.add_command_mapping('windows', 'rm', 'windows', 'del')
default_env_adapter.add_command_mapping('windows', 'ls', 'windows', 'dir')
default_env_adapter.add_command_mapping('windows', 'chmod', 'windows', 'icacls')
default_env_adapter.add_command_mapping('linux', 'del', 'linux', 'rm')
default_env_adapter.add_command_mapping('macos', 'del', 'macos', 'rm')

# Register default path converters
def _windows_path_converter(path: str) -> str:
    """Convert Unix paths to Windows paths."""
    return path.replace('/', '\\')

def _unix_path_converter(path: str) -> str:
    """Convert Windows paths to Unix paths."""
    return path.replace('\\', '/')

default_env_adapter.add_path_converter('windows', _windows_path_converter)
default_env_adapter.add_path_converter('linux', _unix_path_converter)
default_env_adapter.add_path_converter('macos', _unix_path_converter)


def cross_env_command(*args, **kwargs):
    """Decorator for cross-environment commands."""
    from click.decorators import command

    # Extract fallback commands from kwargs
    fallbacks = kwargs.pop('fallbacks', [])

    def decorator(f):
        def new_func(*cmd_args, **cmd_kwargs):
            # Execute with fault tolerance
            result = default_ft_manager.execute_with_retry(lambda: f(*cmd_args, **cmd_kwargs))
            return result

        return command(*args, **kwargs)(new_func)

    return decorator


def env_adapted_option(*args, **kwargs):
    """Decorator for environment-adapted options."""
    from click.decorators import option

    # Wrap the existing callback to adapt paths
    existing_callback = kwargs.pop('callback', None)

    def new_callback(ctx: Context, param: t.Any, value: t.Any):
        if value and isinstance(value, str):
            # Adapt path if needed
            value = default_env_adapter.adapt_command(value).split()[-1]

        if existing_callback:
            return existing_callback(ctx, param, value)

        return value

    kwargs['callback'] = new_callback
    return option(*args, **kwargs)


def run_env_command():
    """Create a command to run environment-adapted commands."""
    from click.decorators import command, argument, option

    @command(name='run-env')
    @argument('command')
    @option('--fallback', multiple=True, help='Fallback commands if main fails')
    def run_env_cmd(command, fallback):
        """Run a command with environment adaptation and fault tolerance."""
        # Adapt the command
        adapted_cmd = default_env_adapter.adapt_command(command)
        echo(style(f"Running adapted command: {adapted_cmd}", fg="cyan"))

        # Execute with fallbacks
        returncode, stdout, stderr = default_env_adapter.execute_with_fallback(adapted_cmd, list(fallback))

        if stdout:
            echo(stdout)
        if stderr:
            echo(style(stderr, fg="red"), err=True)

        return returncode

    return run_env_cmd
