import click
from click.exceptions import ExceptionHandler, DefaultExceptionHandler

# Test 1: Basic command with exception
@click.command()
def test_basic_exception():
    """Test basic exception handling"""
    raise ValueError("This is a test exception")

# Test 2: Command with custom exception handler
class CustomExceptionHandler(ExceptionHandler):
    def capture_exception(self, ctx, exc):
        print(f"Custom handler: Captured exception {type(exc).__name__}")
    
    def format_exception(self, ctx, exc):
        return f"Custom error: {str(exc)}"
    
    def recover_from_exception(self, ctx, exc):
        print(f"Custom handler: Recovering from exception")
        return True

@click.command(exception_handler=CustomExceptionHandler())
def test_custom_handler():
    """Test custom exception handler"""
    raise AttributeError("This is an attribute error")

# Test 3: Command with JSON output format
@click.command(exception_output_format="json")
def test_json_format():
    """Test JSON output format"""
    raise TimeoutError("This is a timeout error")

# Test 4: Command with retry recovery strategy
@click.command(exception_recovery_strategy="retry")
def test_retry_strategy():
    """Test retry recovery strategy"""
    print("Command executed")
    raise RuntimeError("This is a runtime error")

if __name__ == "__main__":
    print("Test 1: Basic exception handling")
    try:
        test_basic_exception()
    except Exception as e:
        print(f"Final exception: {type(e).__name__}")
    
    print("\n" + "="*50 + "\n")
    
    print("Test 2: Custom exception handler")
    try:
        test_custom_handler()
    except Exception as e:
        print(f"Final exception: {type(e).__name__}")
    
    print("\n" + "="*50 + "\n")
    
    print("Test 3: JSON output format")
    try:
        test_json_format()
    except Exception as e:
        print(f"Final exception: {type(e).__name__}")
    
    print("\n" + "="*50 + "\n")
    
    print("Test 4: Retry recovery strategy")
    try:
        test_retry_strategy()
    except Exception as e:
        print(f"Final exception: {type(e).__name__}")