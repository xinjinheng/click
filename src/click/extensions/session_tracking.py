"""Cross-session command execution state tracking and rollback system."""

import os
import json
import uuid
import time
import typing as t
from pathlib import Path
from dataclasses import dataclass, asdict
from collections import OrderedDict

from click.core import Context, Command
from click.utils import echo, style


@dataclass
class CommandExecution:
    """Record of a single command execution."""
    command_name: str
    params: dict
    timestamp: float
    intermediate_results: dict
    parent_execution_id: t.Optional[str] = None


@dataclass
class Session:
    """A command execution session."""
    session_id: str
    start_time: float
    end_time: t.Optional[float] = None
    command_chain: OrderedDict[str, CommandExecution] = None  # execution_id -> CommandExecution
    current_execution_id: t.Optional[str] = None
    metadata: dict = None

    def __post_init__(self):
        if self.command_chain is None:
            self.command_chain = OrderedDict()
        if self.metadata is None:
            self.metadata = {}

    def start_execution(self, command_name: str, params: dict) -> str:
        """Start a new command execution in this session."""
        execution_id = str(uuid.uuid4())
        execution = CommandExecution(
            command_name=command_name,
            params=params,
            timestamp=time.time(),
            intermediate_results={},
            parent_execution_id=self.current_execution_id
        )
        self.command_chain[execution_id] = execution
        self.current_execution_id = execution_id
        return execution_id

    def record_result(self, execution_id: str, key: str, value: t.Any):
        """Record an intermediate result for an execution."""
        if execution_id in self.command_chain:
            self.command_chain[execution_id].intermediate_results[key] = value

    def end_session(self):
        """End the session."""
        self.end_time = time.time()


class SessionTrackingSystem:
    """System for tracking and managing command execution sessions."""

    def __init__(self, storage_path: t.Optional[str] = None):
        self._storage_path = storage_path or os.path.join(os.getcwd(), ".click_sessions")
        self._reverse_operations = {}  # command_name -> reverse_func
        self._sessions = {}  # session_id -> Session

        # Create storage directory if it doesn't exist
        Path(self._storage_path).mkdir(exist_ok=True)

        # Load existing sessions
        self._load_sessions()

    def _load_sessions(self):
        """Load sessions from storage."""
        for file_path in Path(self._storage_path).glob("*.json"):
            try:
                with open(file_path, "r") as f:
                    session_data = json.load(f)
                    session = Session(**session_data)
                    # Convert command_chain back to OrderedDict
                    session.command_chain = OrderedDict(
                        (k, CommandExecution(**v)) for k, v in session_data["command_chain"].items()
                    )
                    self._sessions[session.session_id] = session
            except Exception as e:
                echo(style(f"Warning: Failed to load session from {file_path}: {e}", fg="yellow"), err=True)

    def _save_session(self, session: Session):
        """Save a session to storage."""
        file_path = os.path.join(self._storage_path, f"session_{session.session_id}.json")
        with open(file_path, "w") as f:
            json.dump(asdict(session), f, default=str, indent=2)

    def create_session(self, metadata: t.Optional[dict] = None) -> str:
        """Create a new session."""
        session_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
        session = Session(
            session_id=session_id,
            start_time=time.time(),
            metadata=metadata or {}
        )
        self._sessions[session_id] = session
        self._save_session(session)
        return session_id

    def get_session(self, session_id: str) -> t.Optional[Session]:
        """Retrieve a session by ID."""
        return self._sessions.get(session_id)

    def list_sessions(self) -> list[Session]:
        """List all sessions."""
        return sorted(self._sessions.values(), key=lambda s: s.start_time, reverse=True)

    def register_reverse_operation(self, command_name: str, reverse_func: t.Callable):
        """Register a reverse operation for a command."""
        self._reverse_operations[command_name] = reverse_func

    def record_command_execution(self, ctx: Context, command_name: str, params: dict) -> str:
        """Record a command execution in the current session."""
        # Get or create session
        session_id = ctx.meta.get('session_id')
        if not session_id:
            session_id = self.create_session()
            ctx.meta['session_id'] = session_id

        session = self.get_session(session_id)
        if not session:
            session_id = self.create_session()
            session = self.get_session(session_id)
            ctx.meta['session_id'] = session_id

        # Record execution
        execution_id = session.start_execution(command_name, params)
        self._save_session(session)
        return execution_id

    def record_intermediate_result(self, ctx: Context, execution_id: str, key: str, value: t.Any):
        """Record an intermediate result."""
        session_id = ctx.meta.get('session_id')
        if not session_id:
            return

        session = self.get_session(session_id)
        if not session:
            return

        session.record_result(execution_id, key, value)
        self._save_session(session)

    def revert_to(self, session_id: str, execution_id: t.Optional[str] = None) -> bool:
        """Revert to a previous state in a session."""
        session = self.get_session(session_id)
        if not session:
            echo(style(f"Error: Session {session_id} not found", fg="red"), err=True)
            return False

        # Determine the target execution to revert to
        if execution_id is None:
            # Revert to the beginning
            target_executions = []
        else:
            # Revert up to but not including this execution
            target_executions = []
            found = False
            for exec_id, execution in reversed(session.command_chain.items()):
                if exec_id == execution_id:
                    found = True
                    break
                target_executions.append(execution)

            if not found:
                echo(style(f"Error: Execution {execution_id} not found in session {session_id}", fg="red"), err=True)
                return False

        # Execute reverse operations in reverse order
        for execution in target_executions:
            reverse_func = self._reverse_operations.get(execution.command_name)
            if reverse_func:
                try:
                    echo(style(f"Reverting {execution.command_name}...", fg="cyan"))
                    reverse_func(execution.params, execution.intermediate_results)
                except Exception as e:
                    echo(style(f"Warning: Failed to revert {execution.command_name}: {e}", fg="yellow"), err=True)
            else:
                echo(style(f"Warning: No reverse operation registered for {execution.command_name}", fg="yellow"), err=True)

        echo(style(f"Successfully reverted session {session_id}", fg="green"))
        return True


# Create a default instance
default_session_tracker = SessionTrackingSystem()


def trackable_command(*args, **kwargs):
    """Decorator for trackable commands."""
    from click.decorators import command

    # Wrap the command function
    def decorator(f):
        def new_func(*cmd_args, **cmd_kwargs):
            ctx = cmd_args[0] if cmd_args and hasattr(cmd_args[0], 'command') else None
            if not ctx:
                # Try to get context from kwargs
                ctx = cmd_kwargs.get('ctx')

            if ctx:
                # Record command execution
                command_name = ctx.command.name
                execution_id = default_session_tracker.record_command_execution(ctx, command_name, cmd_kwargs)
                ctx.meta['execution_id'] = execution_id

            # Execute the original function
            result = f(*cmd_args, **cmd_kwargs)

            if ctx:
                # Record result
                default_session_tracker.record_intermediate_result(ctx, ctx.meta['execution_id'], 'result', result)

            return result

        return command(*args, **kwargs)(new_func)

    return decorator


def revert_command():
    """Create a revert command."""
    from click.decorators import command, argument, option

    @command(name='revert')
    @argument('session_id')
    @option('--execution-id', help='Revert up to this execution ID')
    def revert_cmd(session_id, execution_id):
        """Revert to a previous session state."""
        success = default_session_tracker.revert_to(session_id, execution_id)
        return 0 if success else 1

    return revert_cmd


def sessions_command():
    """Create a sessions command to list all sessions."""
    from click.decorators import command

    @command(name='sessions')
    def sessions_cmd():
        """List all command execution sessions."""
        sessions = default_session_tracker.list_sessions()
        if not sessions:
            echo(style("No sessions found", fg="yellow"))
            return

        echo(style("Command Execution Sessions:", fg="green", bold=True))
        for session in sessions:
            status = "Completed" if session.end_time else "Active"
            echo(style(f"- {session.session_id}", fg="cyan"))
            echo(style(f"  Status: {status}", fg="blue"))
            echo(style(f"  Start: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(session.start_time))}", fg="blue"))
            if session.end_time:
                echo(style(f"  End: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(session.end_time))}", fg="blue"))
            echo(style(f"  Commands: {len(session.command_chain)}", fg="blue"))

        return 0

    return sessions_cmd
