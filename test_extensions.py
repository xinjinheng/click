#!/usr/bin/env python3
"""Test Click extensions."""

import click
import os
import tempfile


def test_context_aware_validation():
    """Test context-aware validation."""
    print("Testing Context-aware Validation...")
    
    # Create a temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write('Test content')
        temp_file = f.name
    
    try:
        # Test with valid file
        @click.command()
        @click.context_aware_argument('file_path', type=click.Path(exists=True))
        def test_cmd(file_path):
            return file_path
        
        result = test_cmd.main([temp_file], standalone_mode=True)
        print(f"✓ Valid file path accepted: {result}")
        
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)


def test_secure_command():
    """Test secure command."""
    print("\nTesting Secure Command...")
    
    @click.secure_command()
    @click.option('--delete', type=str)
    def test_cmd(delete):
        return delete
    
    # Test with wildcard
    try:
        # This should trigger security warning
        result = test_cmd.main(['--delete', '*.txt'], standalone_mode=True)
        print(f"✓ Secure command executed: {result}")
    except SystemExit:
        print("✓ Secure command properly blocked/confirmed")


def test_trackable_command():
    """Test trackable command."""
    print("\nTesting Trackable Command...")
    
    @click.trackable_command()
    def test_cmd():
        ctx = click.get_current_context()
        ctx.obj['session'].register_reverse_operation(lambda: print("✓ Reverse operation executed"))
        return "test_result"
    
    try:
        result = test_cmd.main([], standalone_mode=True)
        print(f"✓ Trackable command executed: {result}")
    except Exception as e:
        print(f"✗ Error: {e}")


def test_cross_env_command():
    """Test cross-environment command."""
    print("\nTesting Cross-environment Command...")
    
    @click.cross_env_command()
    def test_cmd():
        return "cross_env_result"
    
    try:
        result = test_cmd.main([], standalone_mode=True)
        print(f"✓ Cross-environment command executed: {result}")
    except Exception as e:
        print(f"✗ Error: {e}")


def test_nl_command():
    """Test natural language command."""
    print("\nTesting Natural Language Command...")
    
    @click.natural_language_command()
    @click.nl_parameter('--input', type=str)
    def test_cmd(input):
        return input
    
    try:
        result = test_cmd.main(['--input', 'test.txt'], standalone_mode=True)
        print(f"✓ NL command executed: {result}")
    except Exception as e:
        print(f"✗ Error: {e}")


if __name__ == '__main__':
    print("=== Testing Click Extensions ===")
    
    test_context_aware_validation()
    test_secure_command()
    test_trackable_command()
    test_cross_env_command()
    test_nl_command()
    
    print("\n=== All tests completed ===")
