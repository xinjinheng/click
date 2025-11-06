#!/usr/bin/env python3
"""Test importing extensions."""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    import click
    import click.extensions
    import click.extensions.context_aware_validation
    import click.extensions.session_tracking
    import click.extensions.natural_language
    import click.extensions.cross_environment
    import click.extensions.security_analysis
    
    print("✓ All extensions imported successfully")
    print(f"Click version: {click.__version__}")
    
    # Test decorators exist
    decorators = [
        'context_aware_option',
        'context_aware_argument',
        'trackable_command',
        'natural_language_command',
        'nl_parameter',
        'cross_env_command',
        'env_adapted_option',
        'secure_command'
    ]
    
    for decorator in decorators:
        if hasattr(click, decorator):
            print(f"✓ {decorator} decorator available")
        else:
            print(f"✗ {decorator} decorator missing")
    
    # Test commands exist
    commands = [
        'revert_command',
        'sessions_command',
        'nlp_parse_command',
        'run_env_command',
        'security_analyze_command'
    ]
    
    for command in commands:
        if hasattr(click, command):
            print(f"✓ {command} command available")
        else:
            print(f"✗ {command} command missing")
            
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
