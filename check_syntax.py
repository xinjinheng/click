#!/usr/bin/env python3
"""Check syntax of extension files."""

import ast
import os


def check_syntax():
    """Check syntax of all extension files."""
    extensions_dir = 'src/click/extensions'
    
    for filename in os.listdir(extensions_dir):
        if filename.endswith('.py'):
            file_path = os.path.join(extensions_dir, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                ast.parse(content)
                print(f"✓ {filename} syntax OK")
            except SyntaxError as e:
                print(f"✗ {filename} syntax error: {e}")
            except Exception as e:
                print(f"✗ {filename} error: {e}")


if __name__ == '__main__':
    check_syntax()
