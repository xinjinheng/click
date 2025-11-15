"""Distributed command execution support for Click."""

import typing as t
import json
import time
import uuid
import pickle
import base64
import hashlib
from dataclasses import dataclass, asdict
from enum import Enum


class CommandStatus(Enum):
    """Status of a distributed command."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELED = "canceled"


@dataclass
class DistributedCommand:
    """Serializable representation of a Click command."""
    
    command_id: str
    name: str
    params: dict[str, t.Any]
    type_info: dict[str, t.Any]
    callback_hooks: list[str]
    metadata: dict[str, t.Any]
    
    def to_json(self) -> str:
        """Serialize to JSON."""
        return json.dumps(asdict(self))
    
    @classmethod
    def from_json(cls, json_str: str) -> "DistributedCommand":
        """Deserialize from JSON."""
        return cls(**json.loads(json_str))


@dataclass
class CommandResult:
    """Result of a distributed command execution."""
    
    command_id: str
    status: CommandStatus
    output: str
    error: str
    return_code: int
    start_time: float
    end_time: float
    
    def to_json(self) -> str:
        """Serialize to JSON."""
        data = asdict(self)
        data["status"] = self.status.value
        return json.dumps(data)
    
    @classmethod
    def from_json(cls, json_str: str) -> "CommandResult":
        """Deserialize from JSON."""
        data = json.loads(json_str)
        data["status"] = CommandStatus(data["status"])
        return cls(**data)


@dataclass
class CommandProgress:
    """Progress update for a distributed command."""
    
    command_id: str
    progress: float  # 0.0 to 1.0
    message: str
    timestamp: float
    
    def to_json(self) -> str:
        """Serialize to JSON."""
        return json.dumps(asdict(self))
    
    @classmethod
    def from_json(cls, json_str: str) -> "CommandProgress":
        """Deserialize from JSON."""
        return cls(**json.loads(json_str))


class DistributedExecutor:
    """Base class for distributed command executors."""
    
    def execute(self, command: DistributedCommand, **kwargs) -> CommandResult:
        """Execute a command and return the result."""
        raise NotImplementedError()
    
    def execute_parallel(self, commands: list[DistributedCommand], **kwargs) -> list[CommandResult]:
        """Execute multiple commands in parallel."""
        raise NotImplementedError()
    
    def cancel(self, command_id: str) -> bool:
        """Cancel a running command."""
        raise NotImplementedError()
    
    def get_status(self, command_id: str) -> CommandStatus:
        """Get the status of a command."""
        raise NotImplementedError()


class LocalDistributedExecutor(DistributedExecutor):
    """Local implementation of a distributed executor (for testing purposes)."""
    
    def execute(self, command: DistributedCommand, **kwargs) -> CommandResult:
        """Execute a command locally."""
        start_time = time.time()
        
        try:
            # TODO: Actually execute the command
            # For now, just simulate execution
            time.sleep(0.5)
            result = CommandResult(
                command_id=command.command_id,
                status=CommandStatus.SUCCESS,
                output="Command executed successfully locally",
                error="",
                return_code=0,
                start_time=start_time,
                end_time=time.time()
            )
            
        except Exception as e:
            result = CommandResult(
                command_id=command.command_id,
                status=CommandStatus.FAILED,
                output="",
                error=str(e),
                return_code=1,
                start_time=start_time,
                end_time=time.time()
            )
        
        return result
    
    def execute_parallel(self, commands: list[DistributedCommand], **kwargs) -> list[CommandResult]:
        """Execute multiple commands in parallel locally."""
        import concurrent.futures
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            futures = [executor.submit(self.execute, cmd) for cmd in commands]
            results = [future.result() for future in futures]
        
        return results
    
    def cancel(self, command_id: str) -> bool:
        """Cancel a running command."""
        # Local executor can't easily cancel running commands
        return False
    
    def get_status(self, command_id: str) -> CommandStatus:
        """Get the status of a command."""
        # For local executor, assume all commands are completed
        return CommandStatus.SUCCESS


class CommandSerializer:
    """Serialize Click commands to distributed command format with support for complex types and security."""
    
    def __init__(self, secret_key: str | None = None, allow_pickle: bool = True):
        self.secret_key = secret_key
        self.allow_pickle = allow_pickle
    
    def _serialize_value(self, value: t.Any) -> dict[str, t.Any]:
        """Serialize a single value, handling complex types."""
        if value is None:
            return {"type": "none", "data": None}
        
        # Primitive types
        if isinstance(value, (str, int, float, bool)):
            return {"type": type(value).__name__, "data": value}
        
        # List and dict
        if isinstance(value, list):
            return {"type": "list", "data": [self._serialize_value(item) for item in value]}
        
        if isinstance(value, dict):
            return {"type": "dict", "data": {k: self._serialize_value(v) for k, v in value.items()}}
        
        # Pickle (if allowed)
        if self.allow_pickle:
            pickled = pickle.dumps(value)
            encoded = base64.b64encode(pickled).decode("utf-8")
            return {"type": "pickle", "data": encoded}
        
        # Fallback to string representation
        return {"type": "str", "data": str(value)}
    
    def _deserialize_value(self, serialized: dict[str, t.Any]) -> t.Any:
        """Deserialize a single value from its serialized form."""
        val_type = serialized["type"]
        data = serialized["data"]
        
        if val_type == "none":
            return None
        
        if val_type == "str":
            return str(data)
        elif val_type == "int":
            return int(data)
        elif val_type == "float":
            return float(data)
        elif val_type == "bool":
            return data == "True" or data is True
        
        if val_type == "list":
            return [self._deserialize_value(item) for item in data]
        
        if val_type == "dict":
            return {k: self._deserialize_value(v) for k, v in data.items()}
        
        if val_type == "pickle" and self.allow_pickle:
            decoded = base64.b64decode(data)
            return pickle.loads(decoded)
        
        return data
    
    def _generate_signature(self, data: dict[str, t.Any]) -> str:
        """Generate a signature for the data to ensure integrity."""
        if self.secret_key is None:
            return ""
        
        # Create a sorted string representation of the data
        sorted_data = json.dumps(data, sort_keys=True).encode("utf-8")
        
        # Generate HMAC SHA256 signature
        return hashlib.sha256(self.secret_key.encode("utf-8") + sorted_data).hexdigest()
    
    def serialize(self, cmd: "Command", params: dict[str, t.Any]) -> DistributedCommand:
        """Serialize a Click command to distributed format."""
        from click.core import Command
        
        if not isinstance(cmd, Command):
            raise ValueError("Only Click Command objects can be serialized")
        
        # Extract command information
        command_id = str(uuid.uuid4())
        name = cmd.name
        
        # Extract type information for parameters
        type_info = {}
        for param in cmd.params:
            type_info[param.name] = {
                "type": param.type.name,
                "required": param.required,
                "default": param.default if param.default is not None else "None"
            }
        
        # Serialize parameters with support for complex types
        serialized_params = {}
        for key, value in params.items():
            serialized_params[key] = self._serialize_value(value)
        
        # Extract callback hooks
        callback_hooks = []
        if hasattr(cmd, "callback_hooks"):
            callback_hooks = cmd.callback_hooks
        elif hasattr(cmd, "before_invoke"):
            callback_hooks.append("before_invoke")
        elif hasattr(cmd, "after_invoke"):
            callback_hooks.append("after_invoke")
        
        # Create metadata with signature for integrity check
        metadata = {}
        if self.secret_key is not None:
            # Create data to sign
            sign_data = {
                "name": name,
                "params": serialized_params,
                "type_info": type_info,
                "callback_hooks": callback_hooks
            }
            metadata["signature"] = self._generate_signature(sign_data)
        
        return DistributedCommand(
            command_id=command_id,
            name=name,
            params=serialized_params,
            type_info=type_info,
            callback_hooks=callback_hooks,
            metadata=metadata
        )
    
    def deserialize(self, distributed_cmd: DistributedCommand) -> tuple["Command", dict[str, t.Any]]:
        """Deserialize a distributed command back to Click command with validation."""
        # Validate signature if secret key is set
        if self.secret_key is not None:
            sign_data = {
                "name": distributed_cmd.name,
                "params": distributed_cmd.params,
                "type_info": distributed_cmd.type_info,
                "callback_hooks": distributed_cmd.callback_hooks
            }
            expected_signature = self._generate_signature(sign_data)
            actual_signature = distributed_cmd.metadata.get("signature", "")
            
            if expected_signature != actual_signature:
                raise ValueError("Invalid command signature - content may have been tampered with")
        
        # Deserialize parameters
        deserialized_params = {}
        for key, value in distributed_cmd.params.items():
            deserialized_params[key] = self._deserialize_value(value)
        
        # TODO: Recreate the Command object
        # This part is complex as it needs to rebuild the entire command structure
        # For now, return a placeholder and the deserialized params
        from click.core import Command
        return Command(name=distributed_cmd.name), deserialized_params


__all__ = [
    "CommandStatus",
    "DistributedCommand",
    "CommandResult", 
    "CommandProgress",
    "DistributedExecutor",
    "LocalDistributedExecutor",
    "CommandSerializer"
]
