import abc
import traceback
import json
import os
from typing import Any, Type, Dict, List, Optional

import click
from click.core import Context, Command


class ExceptionHandler(abc.ABC):
    """抽象异常处理器基类，定义异常捕获、格式化、恢复的接口规范。"""

    @abc.abstractmethod
    def capture_exception(self, ctx: Context, cmd: Command, exception: Exception) -> bool:
        """捕获异常并决定是否处理。

        :param ctx: 命令上下文
        :param cmd: 命令对象
        :param exception: 捕获到的异常
        :return: 如果处理了异常返回True，否则返回False
        """
        pass

    @abc.abstractmethod
    def format_exception(self, ctx: Context, cmd: Command, exception: Exception) -> str:
        """格式化异常信息。

        :param ctx: 命令上下文
        :param cmd: 命令对象
        :param exception: 捕获到的异常
        :return: 格式化后的异常信息字符串
        """
        pass

    @abc.abstractmethod
    def recover_from_exception(self, ctx: Context, cmd: Command, exception: Exception) -> bool:
        """定义异常恢复策略。

        :param ctx: 命令上下文
        :param cmd: 命令对象
        :param exception: 捕获到的异常
        :return: 如果恢复成功返回True，否则返回False
        """
        pass


class DefaultExceptionHandler(ExceptionHandler):
    """默认异常处理器实现。"""

    # 支持的异常类型
    SUPPORTED_EXCEPTIONS: List[Type[Exception]] = [
        AttributeError,
        TimeoutError,
        ValueError,
        TypeError,
        KeyError,
        OSError,
        IOError,
        ImportError,
        ModuleNotFoundError,
    ]

    # 支持的输出格式
    OUTPUT_FORMATS = ["text", "json", "brief", "verbose"]

    # 支持的恢复策略
    RECOVERY_STRATEGIES = ["ignore", "terminate", "retry", "fallback"]

    def __init__(self, output_format: Optional[str] = None, recovery_strategy: Optional[str] = None):
        # 从参数或环境变量获取输出格式
        if output_format:
            self.output_format = output_format.lower()
        else:
            self.output_format = os.getenv("CLICK_EXCEPTION_FORMAT", "text").lower()
        
        if self.output_format not in self.OUTPUT_FORMATS:
            self.output_format = "text"

        # 从参数或环境变量获取恢复策略
        if recovery_strategy:
            self.recovery_strategy = recovery_strategy.lower()
        else:
            self.recovery_strategy = os.getenv("CLICK_RECOVERY_STRATEGY", "terminate").lower()
        
        if self.recovery_strategy not in self.RECOVERY_STRATEGIES:
            self.recovery_strategy = "terminate"

        # 重试次数和延迟
        self.retry_count = int(os.getenv("CLICK_RETRY_COUNT", "1"))
        self.retry_delay = float(os.getenv("CLICK_RETRY_DELAY", "0.5"))

        # 降级函数
        self.fallback_function = None

    def capture_exception(self, ctx: Context, cmd: Command, exception: Exception) -> bool:
        """捕获异常并决定是否处理。"""
        # 从上下文获取配置
        self._update_config_from_context(ctx)

        # 检查是否是支持的异常类型
        for exc_type in self.SUPPORTED_EXCEPTIONS:
            if isinstance(exception, exc_type):
                return True

        # 检查是否是ClickException的子类
        if isinstance(exception, click.ClickException):
            return True

        # 检查是否是用户自定义的异常类型
        if hasattr(cmd, 'exception_types'):
            for exc_type in cmd.exception_types:
                if isinstance(exception, exc_type):
                    return True

        return False

    def format_exception(self, ctx: Context, cmd: Command, exception: Exception) -> str:
        """格式化异常信息。"""
        # 收集异常信息
        exception_info = {
            "error_type": type(exception).__name__,
            "error_message": str(exception),
            "command_name": cmd.name,
            "command_path": ctx.command_path,
            "params": ctx.params,
            "current_dir": os.getcwd(),
            "stack_trace": traceback.format_exc(),
            "timestamp": click.get_current_context().obj.get('timestamp') if click.get_current_context().obj else None,
            "user": os.getenv('USER') or os.getenv('USERNAME'),
        }

        # 根据输出格式格式化异常信息
        if self.output_format == "json":
            return json.dumps(exception_info, indent=2)
        elif self.output_format == "brief":
            return f"Error: {exception_info['error_type']}: {exception_info['error_message']}"
        elif self.output_format == "verbose":
            return self._format_verbose(exception_info)
        else:  # text
            return self._format_text(exception_info)

    def _format_text(self, exception_info: Dict[str, Any]) -> str:
        """以文本格式格式化异常信息。"""
        text = []
        text.append(f"Command failed: {exception_info['command_path']}")
        if exception_info['timestamp']:
            text.append(f"Timestamp: {exception_info['timestamp']}")
        if exception_info['user']:
            text.append(f"User: {exception_info['user']}")
        text.append(f"Error type: {exception_info['error_type']}")
        text.append(f"Error message: {exception_info['error_message']}")
        text.append(f"Command name: {exception_info['command_name']}")
        text.append(f"Parameters: {exception_info['params']}")
        text.append(f"Current directory: {exception_info['current_dir']}")
        text.append(f"Stack trace:")
        text.append(exception_info['stack_trace'])
        return "\n".join(text)

    def _format_verbose(self, exception_info: Dict[str, Any]) -> str:
        """以详细格式格式化异常信息。"""
        text = []
        text.append("=" * 80)
        text.append("COMMAND EXECUTION FAILED")
        text.append("=" * 80)
        if exception_info['timestamp']:
            text.append(f"Timestamp: {exception_info['timestamp']}")
        if exception_info['user']:
            text.append(f"User: {exception_info['user']}")
        text.append(f"Command Path: {exception_info['command_path']}")
        text.append(f"Command Name: {exception_info['command_name']}")
        text.append(f"Error Type: {exception_info['error_type']}")
        text.append(f"Error Message: {exception_info['error_message']}")
        text.append("\nParameters:")
        for key, value in exception_info['params'].items():
            text.append(f"  {key}: {value}")
        text.append(f"\nCurrent Directory: {exception_info['current_dir']}")
        text.append("\nStack Trace:")
        text.append(exception_info['stack_trace'])
        text.append("=" * 80)
        return "\n".join(text)

    def recover_from_exception(self, ctx: Context, cmd: Command, exception: Exception) -> bool:
        """定义异常恢复策略。"""
        if self.recovery_strategy == "ignore":
            # 忽略错误继续执行
            click.echo(f"Ignoring error: {exception}", err=True)
            return True
        elif self.recovery_strategy == "retry":
            # 重试操作
            return self._retry_command(ctx, cmd)
        elif self.recovery_strategy == "fallback":
            # 执行降级函数
            return self._execute_fallback(ctx, cmd, exception)
        else:  # terminate
            # 终止命令
            return False

    def _retry_command(self, ctx: Context, cmd: Command) -> bool:
        """重试执行命令。"""
        import time
        for attempt in range(self.retry_count + 1):
            try:
                click.echo(f"Retrying command (attempt {attempt + 1}/{self.retry_count + 1})...", err=True)
                ctx.invoke(cmd, **ctx.params)
                return True
            except Exception as e:
                if attempt == self.retry_count:
                    click.echo(f"All retry attempts failed: {e}", err=True)
                    return False
                time.sleep(self.retry_delay)

    def _execute_fallback(self, ctx: Context, cmd: Command, exception: Exception) -> bool:
        """执行降级函数。"""
        if self.fallback_function:
            try:
                click.echo(f"Executing fallback function for error: {exception}", err=True)
                self.fallback_function(ctx, cmd, exception)
                return True
            except Exception as e:
                click.echo(f"Fallback function failed: {e}", err=True)
                return False
        else:
            click.echo(f"No fallback function specified for error: {exception}", err=True)
            return False

    def _update_config_from_context(self, ctx: Context) -> None:
        """从上下文更新配置。"""
        if ctx.exception_output_format:
            self.output_format = ctx.exception_output_format.lower()
            if self.output_format not in self.OUTPUT_FORMATS:
                self.output_format = "text"

        if ctx.exception_recovery_strategy:
            self.recovery_strategy = ctx.exception_recovery_strategy.lower()
            if self.recovery_strategy not in self.RECOVERY_STRATEGIES:
                self.recovery_strategy = "terminate"

        if ctx.exception_retry_count is not None:
            self.retry_count = ctx.exception_retry_count

        if ctx.exception_retry_delay is not None:
            self.retry_delay = ctx.exception_retry_delay

        if ctx.exception_fallback_function:
            self.fallback_function = ctx.exception_fallback_function
        for attempt in range(self.retry_count):
            click.echo(f"Retrying command: {cmd.name} (attempt {attempt + 1}/{self.retry_count})")
            try:
                result = cmd.invoke(ctx)
                if result is not None:
                    click.echo(f"Command succeeded after {attempt + 1} attempts")
                    return True
            except Exception as e:
                click.echo(f"Retry {attempt + 1} failed: {e}", err=True)
                
                # 重试延迟
                if attempt < self.retry_count - 1:
                    import time
                    time.sleep(self.retry_delay)
        
        click.echo(f"All {self.retry_count} attempts failed")
        return False

    def _execute_fallback(self, ctx: Context, cmd: Command, exception: Exception) -> bool:
        """执行降级函数。"""
        # 检查命令是否有降级函数
        if hasattr(cmd, 'fallback_function'):
            fallback_func = cmd.fallback_function
        else:
            fallback_func = self.fallback_function
        
        if fallback_func:
            click.echo(f"Executing fallback function for command: {cmd.name}")
            try:
                # 执行降级函数
                result = fallback_func(ctx, cmd, exception)
                if result is not None:
                    click.echo(f"Fallback function succeeded")
                    return True
                else:
                    click.echo(f"Fallback function returned no result")
            except Exception as e:
                click.echo(f"Fallback function failed: {e}", err=True)
        else:
            click.echo(f"No fallback function available for command: {cmd.name}", err=True)
        
        return False

    def _update_config_from_context(self, ctx: Context) -> None:
        """从命令上下文更新配置。"""
        # 从上下文获取输出格式
        if hasattr(ctx, 'exception_output_format') and ctx.exception_output_format:
            output_format = ctx.exception_output_format.lower()
            if output_format in self.OUTPUT_FORMATS:
                self.output_format = output_format

        # 从上下文获取恢复策略
        if hasattr(ctx, 'exception_recovery_strategy') and ctx.exception_recovery_strategy:
            recovery_strategy = ctx.exception_recovery_strategy.lower()
            if recovery_strategy in self.RECOVERY_STRATEGIES:
                self.recovery_strategy = recovery_strategy

        # 从上下文获取重试次数和延迟
        if hasattr(ctx, 'exception_retry_count') and ctx.exception_retry_count:
            retry_count = int(ctx.exception_retry_count)
            if retry_count > 0:
                self.retry_count = retry_count

        if hasattr(ctx, 'exception_retry_delay') and ctx.exception_retry_delay:
            retry_delay = float(ctx.exception_retry_delay)
            if retry_delay >= 0:
                self.retry_delay = retry_delay

        # 从上下文获取降级函数
        if hasattr(ctx, 'exception_fallback_function') and ctx.exception_fallback_function:
            self.fallback_function = ctx.exception_fallback_function


# 全局默认异常处理器
_default_exception_handler = DefaultExceptionHandler()


def get_default_exception_handler() -> ExceptionHandler:
    """获取全局默认异常处理器。"""
    return _default_exception_handler


def set_default_exception_handler(handler: ExceptionHandler) -> None:
    """设置全局默认异常处理器。"""
    global _default_exception_handler
    _default_exception_handler = handler