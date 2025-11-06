"""Natural language command generation and optimization engine."""

import typing as t
import re
from collections import defaultdict

from click.core import Command, Group
from click.utils import echo, style


class NLCommandGenerator:
    """Engine for generating Click commands from natural language."""

    def __init__(self):
        self._command_mappings = defaultdict(list)  # intent -> [(command_name, confidence)]
        self._parameter_mappings = defaultdict(list)  # parameter_name -> [(nl_term, confidence)]
        self._command_index = {}  # command_name -> Command object

    def register_command(self, command: Command, intents: list[str]):
        """Register a command with its natural language intents."""
        self._command_index[command.name] = command
        for intent in intents:
            self._command_mappings[intent.lower()].append((command.name, 1.0))

    def register_parameter(self, command_name: str, param_name: str, nl_terms: list[str]):
        """Register parameter with natural language terms."""
        for term in nl_terms:
            self._parameter_mappings[term.lower()].append((command_name, param_name, 1.0))

    def parse_natural_language(self, nl_input: str) -> t.Optional[dict]:
        """Parse natural language input into command structure."""
        nl_input = nl_input.lower()

        # Simple keyword matching for now (replace with NLP model later)
        best_command = None
        highest_confidence = 0.0

        # Find best matching command
        for intent, commands in self._command_mappings.items():
            if intent in nl_input:
                for cmd_name, confidence in commands:
                    if confidence > highest_confidence:
                        highest_confidence = confidence
                        best_command = cmd_name

        if not best_command:
            return None

        # Extract parameters
        params = {}
        command = self._command_index.get(best_command)
        if not command:
            return None

        # Simple parameter extraction (replace with NLP later)
        for param in command.params:
            if not param.name:
                continue

            # Look for parameter mappings
            for nl_term, mappings in self._parameter_mappings.items():
                for cmd_name, param_name, confidence in mappings:
                    if cmd_name == best_command and param_name == param.name:
                        if nl_term in nl_input:
                            # Extract value (simple regex for now)
                            value_pattern = rf"{nl_term}\s+([^\s]+)"
                            match = re.search(value_pattern, nl_input)
                            if match:
                                params[param_name] = match.group(1)

        return {
            'command': best_command,
            'params': params,
            'confidence': highest_confidence
        }

    def optimize_command_chain(self, command_chain: list[dict]) -> list[dict]:
        """Optimize command chain for efficiency."""
        if not command_chain:
            return []

        # Simple optimization: merge commands with same parameters
        optimized = []
        merged = defaultdict(dict)

        for cmd in command_chain:
            cmd_name = cmd['command']
            if cmd_name not in merged:
                merged[cmd_name] = cmd['params'].copy()
            else:
                # Merge params (keep latest values)
                merged[cmd_name].update(cmd['params'])

        for cmd_name, params in merged.items():
            optimized.append({'command': cmd_name, 'params': params})

        return optimized

    def generate_command_string(self, command_info: dict) -> str:
        """Generate command string from parsed info."""
        cmd_name = command_info['command']
        params = command_info['params']

        cmd_parts = [cmd_name]

        for param_name, value in params.items():
            # Simple parameter formatting (replace with proper Click syntax later)
            if len(param_name) == 1:
                cmd_parts.append(f"-{param_name} {value}")
            else:
                cmd_parts.append(f"--{param_name} {value}")

        return ' '.join(cmd_parts)


class NLCommandOptimizer:
    """Optimizer for Click command chains."""

    def __init__(self):
        self._optimization_rules = []

    def add_rule(self, rule: t.Callable[[list[dict]], list[dict]]):
        """Add an optimization rule."""
        self._optimization_rules.append(rule)

    def optimize(self, command_chain: list[dict]) -> list[dict]:
        """Apply all optimization rules."""
        optimized = command_chain.copy()
        for rule in self._optimization_rules:
            optimized = rule(optimized)
        return optimized


# Create default instances
default_nl_generator = NLCommandGenerator()
default_nl_optimizer = NLCommandOptimizer()


def natural_language_command(*args, **kwargs):
    """Decorator for natural language enabled commands."""
    from click.decorators import command

    # Extract intents from kwargs
    intents = kwargs.pop('nl_intents', [])

    def decorator(f):
        cmd = command(*args, **kwargs)(f)
        # Register command with NL generator
        default_nl_generator.register_command(cmd, intents)
        return cmd

    return decorator


def nl_parameter(*args, **kwargs):
    """Decorator for natural language enabled parameters."""
    from click.decorators import option, argument

    # Extract NL terms from kwargs
    nl_terms = kwargs.pop('nl_terms', [])

    def decorator(f):
        # Apply the original decorator
        if '--' in args or '-' in args[0]:
            # This is an option
            result = option(*args, **kwargs)(f)
        else:
            # This is an argument
            result = argument(*args, **kwargs)(f)

        # Register parameter mappings
        # Note: This is a simplified approach - in real implementation we'd need
        # to extract the command and parameter name more carefully
        return result

    return decorator


def nlp_parse_command():
    """Create a command to parse natural language into Click commands."""
    from click.decorators import command, argument

    @command(name='nlp')
    @argument('natural_language')
    def nlp_cmd(natural_language):
        """Parse natural language input into Click commands."""
        parsed = default_nl_generator.parse_natural_language(natural_language)
        if not parsed:
            echo(style("Error: Could not parse natural language input", fg="red"))
            return 1

        optimized = default_nl_generator.optimize_command_chain([parsed])
        for cmd_info in optimized:
            cmd_str = default_nl_generator.generate_command_string(cmd_info)
            echo(style(f"Generated command: {cmd_str}", fg="green"))
            echo(style(f"Confidence: {parsed['confidence']:.2f}", fg="blue"))

        return 0

    return nlp_cmd
