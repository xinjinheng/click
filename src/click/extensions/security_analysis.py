"""Formal verification-based command security analysis and protection system."""

import typing as t
import re
from dataclasses import dataclass
from enum import Enum

from click.core import Context, Command, Parameter
from click.utils import echo, style
from click.exceptions import Abort


class RiskLevel(Enum):
    """Risk levels for command analysis."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class SecurityRisk:
    """Representation of a security risk."""
    risk_id: str
    description: str
    level: RiskLevel
    command: str
    params: dict
    mitigation: str


class SecurityRule:
    """Base class for security rules."""
    def __init__(self, risk_id: str, description: str, level: RiskLevel, mitigation: str):
        self.risk_id = risk_id
        self.description = description
        self.level = level
        self.mitigation = mitigation

    def check(self, command: str, params: dict) -> t.Optional[SecurityRisk]:
        """Check if the command violates this rule."""
        raise NotImplementedError()


class FormalVerifier:
    """Formal verification engine for command semantics."""

    def __init__(self):
        self._specifications = {}  # command_name -> safety_spec

    def add_specification(self, command_name: str, spec: t.Callable[[dict], bool]):
        """Add a safety specification for a command."""
        self._specifications[command_name] = spec

    def verify(self, command_name: str, params: dict) -> bool:
        """Verify command against its safety specification."""
        spec = self._specifications.get(command_name)
        if not spec:
            return True  # No specification means assume safe

        try:
            return spec(params)
        except Exception:
            return False


class SecurityAnalysisSystem:
    """System for security analysis and protection."""

    def __init__(self):
        self._rules = []
        self._verifier = FormalVerifier()
        self._protection_strategies = {}  # risk_id -> protection_func

    def add_rule(self, rule: SecurityRule):
        """Add a security rule."""
        self._rules.append(rule)

    def add_specification(self, command_name: str, spec: t.Callable[[dict], bool]):
        """Add a safety specification."""
        self._verifier.add_specification(command_name, spec)

    def add_protection_strategy(self, risk_id: str, strategy: t.Callable):
        """Add a protection strategy for a risk."""
        self._protection_strategies[risk_id] = strategy

    def analyze_command(self, command: str, params: dict) -> list[SecurityRisk]:
        """Analyze a command for security risks."""
        risks = []

        # Check all security rules
        for rule in self._rules:
            risk = rule.check(command, params)
            if risk:
                risks.append(risk)

        # Verify against formal specifications
        if not self._verifier.verify(command, params):
            risks.append(SecurityRisk(
                risk_id="FORMAL_VERIFICATION_FAILED",
                description="Command failed formal safety verification",
                level=RiskLevel.HIGH,
                command=command,
                params=params,
                mitigation="Review command parameters and safety specifications"
            ))

        return risks

    def enforce_protection(self, ctx: Context, command: str, params: dict) -> bool:
        """Enforce protection mechanisms for detected risks."""
        risks = self.analyze_command(command, params)

        if not risks:
            return True  # No risks, proceed

        # Display risks
        echo(style("Security Analysis Results:", fg="red", bold=True))
        for risk in risks:
            level_color = {
                RiskLevel.LOW: "green",
                RiskLevel.MEDIUM: "yellow",
                RiskLevel.HIGH: "red",
                RiskLevel.CRITICAL: "red"
            }[risk.level]
            echo(style(f"- [{risk.level.name}] {risk.description}", fg=level_color))
            echo(style(f"  Mitigation: {risk.mitigation}", fg="blue"))

        # Check if any critical risks
        has_critical = any(risk.level == RiskLevel.CRITICAL for risk in risks)
        has_high = any(risk.level == RiskLevel.HIGH for risk in risks)

        if has_critical:
            echo(style("Critical risks detected! Command execution blocked.", fg="red", bold=True))
            return False

        # Ask for confirmation for high/medium risks
        if has_high or any(risk.level == RiskLevel.MEDIUM for risk in risks):
            if not echo(style("Do you want to proceed? (y/n): ", fg="yellow"), nl=False):
                response = input().strip().lower()
                if response not in ['y', 'yes']:
                    raise Abort()

        # Apply protection strategies
        for risk in risks:
            strategy = self._protection_strategies.get(risk.risk_id)
            if strategy:
                strategy(ctx, command, params)

        return True


# Built-in security rules
class WildcardPathRule(SecurityRule):
    """Rule to check for potentially dangerous wildcard paths."""
    def __init__(self):
        super().__init__(
            risk_id="WILDCARD_PATH",
            description="Potentially dangerous wildcard path detected",
            level=RiskLevel.MEDIUM,
            mitigation="Review wildcard pattern to avoid unintended file deletion"
        )

    def check(self, command: str, params: dict) -> t.Optional[SecurityRisk]:
        if command in ['rm', 'delete', 'remove']:
            for param_name, value in params.items():
                if isinstance(value, str) and ('*' in value or '?' in value):
                    # Check for root path wildcards
                    if value.startswith('/*') or value.startswith('\\*'):
                        self.level = RiskLevel.HIGH
                    return SecurityRisk(
                        risk_id=self.risk_id,
                        description=self.description,
                        level=self.level,
                        command=command,
                        params=params,
                        mitigation=self.mitigation
                    )
        return None


class PermissionElevationRule(SecurityRule):
    """Rule to check for permission elevation attempts."""
    def __init__(self):
        super().__init__(
            risk_id="PERMISSION_ELEVATION",
            description="Potential permission elevation detected",
            level=RiskLevel.HIGH,
            mitigation="Review command for unintended privilege escalation"
        )

    def check(self, command: str, params: dict) -> t.Optional[SecurityRisk]:
        if command in ['sudo', 'su', 'chmod', 'chown']:
            if command == 'chmod':
                for param_name, value in params.items():
                    if isinstance(value, str) and re.match(r'^777$', value):
                        return SecurityRisk(
                            risk_id=self.risk_id,
                            description="World-writable permissions detected",
                            level=RiskLevel.HIGH,
                            command=command,
                            params=params,
                            mitigation="Use more restrictive permissions"
                        )
            return SecurityRisk(
                risk_id=self.risk_id,
                description=self.description,
                level=self.level,
                command=command,
                params=params,
                mitigation=self.mitigation
            )
        return None


class ResourceExhaustionRule(SecurityRule):
    """Rule to check for potential resource exhaustion."""
    def __init__(self):
        super().__init__(
            risk_id="RESOURCE_EXHAUSTION",
            description="Potential resource exhaustion detected",
            level=RiskLevel.MEDIUM,
            mitigation="Review command for resource intensive operations"
        )

    def check(self, command: str, params: dict) -> t.Optional[SecurityRisk]:
        if command in ['dd', 'cp', 'rsync']:
            for param_name, value in params.items():
                if isinstance(value, str) and ('/dev/zero' in value or '/dev/random' in value):
                    return SecurityRisk(
                        risk_id=self.risk_id,
                        description="Potential infinite resource consumption detected",
                        level=RiskLevel.HIGH,
                        command=command,
                        params=params,
                        mitigation="Avoid using infinite resource sources"
                    )
        return None


# Built-in protection strategies
def dry_run_protection(ctx: Context, command: str, params: dict):
    """Add dry-run parameter to command."""
    if command in ['rm', 'chmod', 'chown']:
        echo(style(f"Adding --dry-run to {command} command for safety", fg="cyan"))
        params['dry_run'] = True


def sandbox_protection(ctx: Context, command: str, params: dict):
    """Suggest sandbox execution."""
    echo(style(f"Consider running {command} in a sandbox environment", fg="yellow"))


# Create default instance
default_security_system = SecurityAnalysisSystem()

# Register built-in rules
default_security_system.add_rule(WildcardPathRule())
default_security_system.add_rule(PermissionElevationRule())
default_security_system.add_rule(ResourceExhaustionRule())

# Register protection strategies
default_security_system.add_protection_strategy("WILDCARD_PATH", dry_run_protection)
default_security_system.add_protection_strategy("PERMISSION_ELEVATION", sandbox_protection)


def secure_command(*args, **kwargs):
    """Decorator for secure commands."""
    from click.decorators import command

    def decorator(f):
        def new_func(*cmd_args, **cmd_kwargs):
            ctx = cmd_args[0] if cmd_args and hasattr(cmd_args[0], 'command') else None
            if not ctx:
                return f(*cmd_args, **cmd_kwargs)

            command_name = ctx.command.name
            # Enforce security checks
            if not default_security_system.enforce_protection(ctx, command_name, cmd_kwargs):
                raise Abort()

            # Execute the original function
            return f(*cmd_args, **cmd_kwargs)

        return command(*args, **kwargs)(new_func)

    return decorator


def security_analyze_command():
    """Create a command to analyze security of commands."""
    from click.decorators import command, argument

    @command(name='security-analyze')
    @argument('command')
    def security_analyze_cmd(command):
        """Analyze a command for security risks."""
        # Simple parsing for demonstration
        parts = command.split()
        if not parts:
            echo(style("Error: No command provided", fg="red"))
            return 1

        cmd_name = parts[0]
        params = {}

        # Simple parameter extraction
        for part in parts[1:]:
            if part.startswith('--'):
                param_name = part[2:]
                params[param_name] = True
            elif part.startswith('-'):
                param_name = part[1:]
                params[param_name] = True

        risks = default_security_system.analyze_command(cmd_name, params)

        if not risks:
            echo(style("No security risks detected", fg="green"))
            return 0

        # Display results
        echo(style("Security Risks Detected:", fg="red", bold=True))
        for risk in risks:
            level_color = {
                RiskLevel.LOW: "green",
                RiskLevel.MEDIUM: "yellow",
                RiskLevel.HIGH: "red",
                RiskLevel.CRITICAL: "red"
            }[risk.level]
            echo(style(f"[{risk.level.name}] {risk.description}", fg=level_color))
            echo(style(f"  Command: {risk.command}", fg="blue"))
            echo(style(f"  Params: {risk.params}", fg="blue"))
            echo(style(f"  Mitigation: {risk.mitigation}", fg="blue"))

        return 1

    return security_analyze_cmd
