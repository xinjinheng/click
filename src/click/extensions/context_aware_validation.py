"""Context-aware parameter validation and adaptive correction engine."""

import os
import typing as t
import difflib
from pathlib import Path

from click.core import Context, Parameter
from click.exceptions import BadParameter
from click.utils import echo, style


class ContextAwareValidationEngine:
    """Engine for context-aware parameter validation and adaptive correction."""

    def __init__(self):
        self._validators = []
        self._correctors = []
        self._context_providers = []

    def add_validator(self, validator: t.Callable[[Context, Parameter, t.Any], bool]):
        """Add a custom validator function."""
        self._validators.append(validator)

    def add_corrector(self, corrector: t.Callable[[Context, Parameter, t.Any], t.Optional[t.Any]]):
        """Add a custom corrector function."""
        self._correctors.append(corrector)

    def add_context_provider(self, provider: t.Callable[[Context], dict]):
        """Add a context provider function."""
        self._context_providers.append(provider)

    def get_context(self, ctx: Context) -> dict:
        """Gather all context information."""
        context = {
            'env_vars': dict(os.environ),
            'cwd': os.getcwd(),
            'command_chain': [cmd.name for cmd in ctx.command_stack],
            'params': ctx.params.copy(),
        }

        for provider in self._context_providers:
            context.update(provider(ctx))

        return context

    def validate_and_correct(self, ctx: Context, param: Parameter, value: t.Any) -> t.Any:
        """Validate parameter and attempt to correct if invalid."""
        context = self.get_context(ctx)
        original_value = value

        # First run all validators
        for validator in self._validators:
            if not validator(ctx, param, value):
                # Try to correct the value
                corrected = None
                for corrector in self._correctors:
                    corrected = corrector(ctx, param, value)
                    if corrected is not None:
                        break

                if corrected is not None:
                    # Ask user for confirmation
                    echo(style(f"Warning: {param.name} value '{value}' is invalid in current context.", fg="yellow"))
                    echo(style(f"Suggested correction: '{corrected}'", fg="cyan"))
                    if echo(style("Accept correction? (y/n): ", fg="yellow"), nl=False):
                        response = input().strip().lower()
                        if response in ['y', 'yes']:
                            value = corrected
                        else:
                            # Ask for forced use
                            echo(style("Do you want to force use the original value? (y/n): ", fg="red"), nl=False)
                            response = input().strip().lower()
                            if response not in ['y', 'yes']:
                                raise BadParameter(f"Invalid value for {param.name}: {value}", ctx=ctx, param=param)
                else:
                    raise BadParameter(f"Invalid value for {param.name}: {value}", ctx=ctx, param=param)

        return value


# Built-in validators and correctors
def _file_path_validator(ctx: Context, param: Parameter, value: t.Any) -> bool:
    """Validate file path exists."""
    if not value or not isinstance(value, str):
        return True

    return os.path.exists(value)

def _file_path_corrector(ctx: Context, param: Parameter, value: str) -> t.Optional[str]:
    """Correct file path by finding similar names."""
    if not value:
        return None

    path = Path(value)
    if path.exists():
        return None

    # Look for similar filenames in the same directory
    if not path.parent.exists():
        return None

    files = list(path.parent.iterdir())
    file_names = [f.name for f in files]
    similar = difflib.get_close_matches(path.name, file_names, n=1, cutoff=0.6)

    if similar:
        return str(path.parent / similar[0])

    return None

def _log_level_validator(ctx: Context, param: Parameter, value: t.Any) -> bool:
    """Validate log level against configuration."""
    if not value or not isinstance(value, str):
        return True

    # Check if there's a log configuration in context
    log_config = ctx.meta.get('log_config', {})
    if not log_config:
        return True

    allowed_levels = log_config.get('allowed_levels', [])
    if not allowed_levels:
        return True

    return value.lower() in [level.lower() for level in allowed_levels]

def _log_level_corrector(ctx: Context, param: Parameter, value: str) -> t.Optional[str]:
    """Correct log level to nearest allowed value."""
    if not value:
        return None

    log_config = ctx.meta.get('log_config', {})
    allowed_levels = log_config.get('allowed_levels', [])
    if not allowed_levels:
        return None

    # Find the closest match
    similar = difflib.get_close_matches(value.lower(), [level.lower() for level in allowed_levels], n=1, cutoff=0.5)

    if similar:
        return similar[0]

    # Return the first allowed level if no match
    return allowed_levels[0]


# Create a default engine instance
default_validation_engine = ContextAwareValidationEngine()
default_validation_engine.add_validator(_file_path_validator)
default_validation_engine.add_corrector(_file_path_corrector)
default_validation_engine.add_validator(_log_level_validator)
default_validation_engine.add_corrector(_log_level_corrector)


def context_aware_option(*args, **kwargs):
    """Decorator for context-aware options."""
    from click.decorators import option

    # Wrap the existing callback
    existing_callback = kwargs.pop('callback', None)

    def new_callback(ctx: Context, param: Parameter, value: t.Any):
        # Run validation and correction
        corrected_value = default_validation_engine.validate_and_correct(ctx, param, value)

        # Run existing callback if any
        if existing_callback:
            return existing_callback(ctx, param, corrected_value)

        return corrected_value

    kwargs['callback'] = new_callback
    return option(*args, **kwargs)


def context_aware_argument(*args, **kwargs):
    """Decorator for context-aware arguments."""
    from click.decorators import argument

    # Wrap the existing callback
    existing_callback = kwargs.pop('callback', None)

    def new_callback(ctx: Context, param: Parameter, value: t.Any):
        # Run validation and correction
        corrected_value = default_validation_engine.validate_and_correct(ctx, param, value)

        # Run existing callback if any
        if existing_callback:
            return existing_callback(ctx, param, corrected_value)

        return corrected_value

    kwargs['callback'] = new_callback
    return argument(*args, **kwargs)
