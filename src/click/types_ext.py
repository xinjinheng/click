"""Extended type system for Click."""

import typing as t
from typing import Any

from click import ParamType, BadParameter
from click.core import Context, Parameter

try:
    from pydantic import BaseModel, ValidationError
    from pydantic.json_schema import generate_json_schema
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False


def _pydantic_error_to_click_errors(e: ValidationError) -> list[str]:
    """Convert Pydantic ValidationError to Click error messages."""
    errors = []
    for error in e.errors():
        loc = " -> ".join(str(loc) for loc in error["loc"])
        msg = error["msg"]
        type_ = error["type"]
        
        # Generate more user-friendly messages
        if type_ == "value_error.email":
            msg = f"invalid email address: {msg}"
            if "@" not in error["input"]:
                msg += " (did you forget the @ symbol?)"
        elif type_ == "value_error.url":
            msg = f"invalid URL: {msg}"
        elif type_ == "value_error.number.not_gt" and error["ctx"].get("limit_value"):
            limit = error["ctx"]["limit_value"]
            msg = f"must be greater than {limit}"
        elif type_ == "value_error.number.not_lt" and error["ctx"].get("limit_value"):
            limit = error["ctx"]["limit_value"]
            msg = f"must be less than {limit}"
        elif type_ == "value_error.str.min_length" and error["ctx"].get("limit_value"):
            limit = error["ctx"]["limit_value"]
            msg = f"must be at least {limit} characters long"
        elif type_ == "value_error.str.max_length" and error["ctx"].get("limit_value"):
            limit = error["ctx"]["limit_value"]
            msg = f"must be at most {limit} characters long"
        elif type_ == "value_error.str.regex" and error["ctx"].get("pattern"):
            pattern = error["ctx"]["pattern"]
            msg = f"must match regex pattern: {pattern}"
        
        errors.append(f"{loc}: {msg}" if loc else msg)
    
    return errors


class PydanticType(ParamType):
    """Parameter type that validates against a Pydantic model."""
    
    name = "pydantic_model"
    
    def __init__(self, model: t.Type[BaseModel]):
        if not PYDANTIC_AVAILABLE:
            raise RuntimeError("Pydantic is not installed. Please install it with 'pip install pydantic'")
        
        self.model = model
        self.json_schema = generate_json_schema(model)
    
    def convert(self, value: Any, param: t.Optional[Parameter], ctx: t.Optional[Context]) -> BaseModel:
        if isinstance(value, self.model):
            return value
        
        try:
            if isinstance(value, str):
                import json
                value = json.loads(value)
            
            return self.model.model_validate(value)
        except json.JSONDecodeError:
            raise BadParameter(f"Invalid JSON string: {value}")
        except ValidationError as e:
            errors = _pydantic_error_to_click_errors(e)
            raise BadParameter(", ".join(errors))
    
    def get_metavar(self, param: Parameter) -> str:
        return f"JSON_{self.model.__name__.upper()}"


class JSONSchemaValidator(ParamType):
    """Parameter type that validates against a JSON Schema."""
    
    name = "json_schema"
    
    def __init__(self, schema: dict[str, Any]):
        try:
            from jsonschema import validate
            self.validate = validate
            self.schema = schema
        except ImportError:
            raise RuntimeError("jsonschema is not installed. Please install it with 'pip install jsonschema'")
    
    def convert(self, value: Any, param: t.Optional[Parameter], ctx: t.Optional[Context]) -> Any:
        try:
            if isinstance(value, str):
                import json
                value = json.loads(value)
            
            self.validate(instance=value, schema=self.schema)
            return value
        except json.JSONDecodeError:
            raise BadParameter(f"Invalid JSON string: {value}")
        except Exception as e:
            raise BadParameter(f"Invalid value: {str(e)}")
    
    def get_metavar(self, param: Parameter) -> str:
        return "JSON_VALUE"


class DependentType(ParamType):
    """Parameter type that depends on another parameter's value."""
    
    name = "dependent_type"
    
    def __init__(self, dependency_param: str, condition: t.Callable[[Any], bool], type: ParamType):
        self.dependency_param = dependency_param
        self.condition = condition
        self.type = type
    
    def convert(self, value: Any, param: t.Optional[Parameter], ctx: t.Optional[Context]) -> Any:
        if ctx is None:
            return self.type.convert(value, param, ctx)
        
        # Check if the dependency parameter is present in the context
        if self.dependency_param in ctx.params:
            dep_value = ctx.params[self.dependency_param]
            if self.condition(dep_value):
                return self.type.convert(value, param, ctx)
        
        # If condition is not met, return the value as-is (or handle differently?)
        return value
    
    def get_metavar(self, param: Parameter) -> str:
        return self.type.get_metavar(param)


__all__ = ["PydanticType", "JSONSchemaValidator", "DependentType"]
