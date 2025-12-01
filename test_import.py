try:
    import click
    print("Click imported successfully!")
    print(f"Click version: {click.__version__}")
except Exception as e:
    print(f"Error importing Click: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()