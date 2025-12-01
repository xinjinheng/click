from __future__ import annotations

import collections.abc as cabc
import json
import os
import traceback
import typing as t
from abc import ABC, abstractmethod
from gettext import gettext as _
from gettext import ngettext

from ._compat import get_text_stderr
from .globals import resolve_color_default
from .utils import echo
from .utils import format_filename

if t.TYPE_CHECKING:
    from .core import Context

class ExceptionHandler(ABC):
    """Abstract base class for exception handlers.
    
    Defines the interface for capturing, formatting, and recovering from exceptions
    in Click commands.
    """
    
    @abstractmethod
    def capture_exception(self, ctx: "Context", exc: Exception) -> None:
        """Capture the exception and any relevant context information.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        """
        pass
    
    @abstractmethod
    def format_exception(self, ctx: "Context", exc: Exception) -> str:
        """Format the exception into a string for output.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        :return: Formatted exception string.
        """
        pass
    
    @abstractmethod
    def recover_from_exception(self, ctx: "Context", exc: Exception) -> bool:
        """Define the recovery strategy for the exception.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        :return: True if the command should continue execution, False otherwise.
        """
        pass


class DefaultExceptionHandler(ExceptionHandler):
    """Default exception handler for Click commands.
    
    Supports capturing common exceptions, multiple output formats, and basic
    recovery strategies.
    """
    
    def __init__(self):
        self.output_format = os.environ.get("CLICK_EXCEPTION_FORMAT", "text").lower()
        self.recovery_strategy = "terminate"
    
    def capture_exception(self, ctx: "Context", exc: Exception) -> None:
        """Capture the exception and store it in the context for later use.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        """
        if not hasattr(ctx, "_captured_exceptions"):
            ctx._captured_exceptions = []
        ctx._captured_exceptions.append(exc)
    
    def format_exception(self, ctx: "Context", exc: Exception) -> str:
        """Format the exception into the specified output format.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        :return: Formatted exception string.
        """
        if self.output_format == "json":
            return self._format_json(ctx, exc)
        elif self.output_format == "brief":
            return self._format_brief(ctx, exc)
        else:
            return self._format_text(ctx, exc)
    
    def _format_text(self, ctx: "Context", exc: Exception) -> str:
        """Format the exception as plain text with detailed information.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        :return: Formatted text string.
        """
        lines = []
        lines.append(f"Error: {type(exc).__name__}: {str(exc)}")
        lines.append(f"Command: {ctx.command_path}")
        lines.append(f"Arguments: {ctx.args}")
        lines.append(f"Parameters: {ctx.params}")
        lines.append(f"Working Directory: {os.getcwd()}")
        lines.append("Stack Trace:")
        lines.append(traceback.format_exc())
        return "\n".join(lines)
    
    def _format_brief(self, ctx: "Context", exc: Exception) -> str:
        """Format the exception in a brief, one-line format.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        :return: Formatted brief string.
        """
        return f"Error: {type(exc).__name__}: {str(exc)} (Command: {ctx.command_path})"
    
    def _format_json(self, ctx: "Context", exc: Exception) -> str:
        """Format the exception as JSON with structured information.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        :return: Formatted JSON string.
        """
        error_data = {
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "command": ctx.command_path,
            "arguments": ctx.args,
            "parameters": ctx.params,
            "working_directory": os.getcwd(),
            "stack_trace": traceback.format_exc().splitlines(),
        }
        return json.dumps(error_data, indent=2)
    
    def recover_from_exception(self, ctx: "Context", exc: Exception) -> bool:
        """Implement the recovery strategy based on the configured strategy.
        
        :param ctx: The current Click context.
        :param exc: The exception that was raised.
        :return: True if the command should continue execution, False otherwise.
        """
        strategy = ctx.params.get("on_error", self.recovery_strategy).lower()
        
        if strategy == "ignore":
            return True
        elif strategy == "retry":
            # Simple retry: just return True to continue execution
            # Note: This is a basic implementation - actual retry logic would need
            # to be handled in the command invocation loop
            return True
        elif strategy == "terminate":
            return False
        else:
            # Unknown strategy, default to terminate
            return False


if t.TYPE_CHECKING:
    from .core import Command
    from .core import Context
    from .core import Parameter


def _join_param_hints(param_hint: cabc.Sequence[str] | str | None) -> str | None:
    if param_hint is not None and not isinstance(param_hint, str):
        return " / ".join(repr(x) for x in param_hint)

    return param_hint


class ClickException(Exception):
    """An exception that Click can handle and show to the user."""

    #: The exit code for this exception.
    exit_code = 1

    def __init__(self, message: str) -> None:
        super().__init__(message)
        # The context will be removed by the time we print the message, so cache
        # the color settings here to be used later on (in `show`)
        self.show_color: bool | None = resolve_color_default()
        self.message = message

    def format_message(self) -> str:
        return self.message

    def __str__(self) -> str:
        return self.message

    def show(self, file: t.IO[t.Any] | None = None) -> None:
        if file is None:
            file = get_text_stderr()

        echo(
            _("Error: {message}").format(message=self.format_message()),
            file=file,
            color=self.show_color,
        )


class UsageError(ClickException):
    """An internal exception that signals a usage error.  This typically
    aborts any further handling.

    :param message: the error message to display.
    :param ctx: optionally the context that caused this error.  Click will
                fill in the context automatically in some situations.
    """

    exit_code = 2

    def __init__(self, message: str, ctx: Context | None = None) -> None:
        super().__init__(message)
        self.ctx = ctx
        self.cmd: Command | None = self.ctx.command if self.ctx else None

    def show(self, file: t.IO[t.Any] | None = None) -> None:
        if file is None:
            file = get_text_stderr()
        color = None
        hint = ""
        if (
            self.ctx is not None
            and self.ctx.command.get_help_option(self.ctx) is not None
        ):
            hint = _("Try '{command} {option}' for help.").format(
                command=self.ctx.command_path, option=self.ctx.help_option_names[0]
            )
            hint = f"{hint}\n"
        if self.ctx is not None:
            color = self.ctx.color
            echo(f"{self.ctx.get_usage()}\n{hint}", file=file, color=color)
        echo(
            _("Error: {message}").format(message=self.format_message()),
            file=file,
            color=color,
        )


class BadParameter(UsageError):
    """An exception that formats out a standardized error message for a
    bad parameter.  This is useful when thrown from a callback or type as
    Click will attach contextual information to it (for instance, which
    parameter it is).

    .. versionadded:: 2.0

    :param param: the parameter object that caused this error.  This can
                  be left out, and Click will attach this info itself
                  if possible.
    :param param_hint: a string that shows up as parameter name.  This
                       can be used as alternative to `param` in cases
                       where custom validation should happen.  If it is
                       a string it's used as such, if it's a list then
                       each item is quoted and separated.
    """

    def __init__(
        self,
        message: str,
        ctx: Context | None = None,
        param: Parameter | None = None,
        param_hint: cabc.Sequence[str] | str | None = None,
    ) -> None:
        super().__init__(message, ctx)
        self.param = param
        self.param_hint = param_hint

    def format_message(self) -> str:
        if self.param_hint is not None:
            param_hint = self.param_hint
        elif self.param is not None:
            param_hint = self.param.get_error_hint(self.ctx)  # type: ignore
        else:
            return _("Invalid value: {message}").format(message=self.message)

        return _("Invalid value for {param_hint}: {message}").format(
            param_hint=_join_param_hints(param_hint), message=self.message
        )


class MissingParameter(BadParameter):
    """Raised if click required an option or argument but it was not
    provided when invoking the script.

    .. versionadded:: 4.0

    :param param_type: a string that indicates the type of the parameter.
                       The default is to inherit the parameter type from
                       the given `param`.  Valid values are ``'parameter'``,
                       ``'option'`` or ``'argument'``.
    """

    def __init__(
        self,
        message: str | None = None,
        ctx: Context | None = None,
        param: Parameter | None = None,
        param_hint: cabc.Sequence[str] | str | None = None,
        param_type: str | None = None,
    ) -> None:
        super().__init__(message or "", ctx, param, param_hint)
        self.param_type = param_type

    def format_message(self) -> str:
        if self.param_hint is not None:
            param_hint: cabc.Sequence[str] | str | None = self.param_hint
        elif self.param is not None:
            param_hint = self.param.get_error_hint(self.ctx)  # type: ignore
        else:
            param_hint = None

        param_hint = _join_param_hints(param_hint)
        param_hint = f" {param_hint}" if param_hint else ""

        param_type = self.param_type
        if param_type is None and self.param is not None:
            param_type = self.param.param_type_name

        msg = self.message
        if self.param is not None:
            msg_extra = self.param.type.get_missing_message(
                param=self.param, ctx=self.ctx
            )
            if msg_extra:
                if msg:
                    msg += f". {msg_extra}"
                else:
                    msg = msg_extra

        msg = f" {msg}" if msg else ""

        # Translate param_type for known types.
        if param_type == "argument":
            missing = _("Missing argument")
        elif param_type == "option":
            missing = _("Missing option")
        elif param_type == "parameter":
            missing = _("Missing parameter")
        else:
            missing = _("Missing {param_type}").format(param_type=param_type)

        return f"{missing}{param_hint}.{msg}"

    def __str__(self) -> str:
        if not self.message:
            param_name = self.param.name if self.param else None
            return _("Missing parameter: {param_name}").format(param_name=param_name)
        else:
            return self.message


class NoSuchOption(UsageError):
    """Raised if click attempted to handle an option that does not
    exist.

    .. versionadded:: 4.0
    """

    def __init__(
        self,
        option_name: str,
        message: str | None = None,
        possibilities: cabc.Sequence[str] | None = None,
        ctx: Context | None = None,
    ) -> None:
        if message is None:
            message = _("No such option: {name}").format(name=option_name)

        super().__init__(message, ctx)
        self.option_name = option_name
        self.possibilities = possibilities

    def format_message(self) -> str:
        if not self.possibilities:
            return self.message

        possibility_str = ", ".join(sorted(self.possibilities))
        suggest = ngettext(
            "Did you mean {possibility}?",
            "(Possible options: {possibilities})",
            len(self.possibilities),
        ).format(possibility=possibility_str, possibilities=possibility_str)
        return f"{self.message} {suggest}"


class BadOptionUsage(UsageError):
    """Raised if an option is generally supplied but the use of the option
    was incorrect.  This is for instance raised if the number of arguments
    for an option is not correct.

    .. versionadded:: 4.0

    :param option_name: the name of the option being used incorrectly.
    """

    def __init__(
        self, option_name: str, message: str, ctx: Context | None = None
    ) -> None:
        super().__init__(message, ctx)
        self.option_name = option_name


class BadArgumentUsage(UsageError):
    """Raised if an argument is generally supplied but the use of the argument
    was incorrect.  This is for instance raised if the number of values
    for an argument is not correct.

    .. versionadded:: 6.0
    """


class NoArgsIsHelpError(UsageError):
    def __init__(self, ctx: Context) -> None:
        self.ctx: Context
        super().__init__(ctx.get_help(), ctx=ctx)

    def show(self, file: t.IO[t.Any] | None = None) -> None:
        echo(self.format_message(), file=file, err=True, color=self.ctx.color)


class FileError(ClickException):
    """Raised if a file cannot be opened."""

    def __init__(self, filename: str, hint: str | None = None) -> None:
        if hint is None:
            hint = _("unknown error")

        super().__init__(hint)
        self.ui_filename: str = format_filename(filename)
        self.filename = filename

    def format_message(self) -> str:
        return _("Could not open file {filename!r}: {message}").format(
            filename=self.ui_filename, message=self.message
        )


class Abort(RuntimeError):
    """An internal signalling exception that signals Click to abort."""


class Exit(RuntimeError):
    """An exception that indicates that the application should exit with some
    status code.

    :param code: the status code to exit with.
    """

    __slots__ = ("exit_code",)

    def __init__(self, code: int = 0) -> None:
        self.exit_code: int = code
