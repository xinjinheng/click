import sys
import os

# Add the src directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
sys.path.insert(0, src_dir)

print(f"Added {src_dir} to path")

# Try to import click
try:
    import click
    print("Click imported successfully!")
    print(f"Click version: {click.__version__}")
    print("Available attributes:")
    print(f"  - Command: {hasattr(click, 'Command')}")
    print(f"  - command: {hasattr(click, 'command')}")
    print(f"  - group: {hasattr(click, 'group')}")
    print(f"  - option: {hasattr(click, 'option')}")
    print(f"  - PydanticType: {hasattr(click, 'PydanticType')}")
    print(f"  - DistributedCommand: {hasattr(click, 'DistributedCommand')}")
    print(f"  - CommandStatus: {hasattr(click, 'CommandStatus')}")
except Exception as e:
    print(f"Error importing click: {e}")
    import traceback
    traceback.print_exc()
