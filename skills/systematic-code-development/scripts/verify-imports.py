"""Verify all module imports resolve correctly for Jarvis AI OS."""

import importlib
import re
import sys
import os

# Ensure src is on path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

_ROOTS = tuple(
    os.path.realpath(os.path.join(os.path.dirname(__file__), '..', name))
    for name in ('src', 'tests')
)
_SEGMENT = re.compile(r'^[A-Za-z_]\w*$')


def verify_module(module_path: str) -> bool:
    """Verify a module can be imported without errors.

    Only files under this skill's sibling src/ or tests/ roots are
    imported; anything outside is refused, never imported.
    """
    real = os.path.realpath(module_path)
    root = next(
        (r for r in _ROOTS if real == r or real.startswith(r + os.sep)),
        None,
    )
    if root is None or not real.endswith('.py'):
        print(f"✗ {module_path} - refused: outside src/tests roots")
        return False
    try:
        rel_path = os.path.relpath(real, root)
        import_path = rel_path[:-3].replace(os.sep, '.')
        if import_path.endswith('.__init__'):
            import_path = import_path[:-len('.__init__')]
        if not all(_SEGMENT.match(part)
                   for part in import_path.split('.')):
            print(f"✗ {module_path} - refused: unsafe module name")
            return False
        importlib.import_module(import_path)
        print(f"✓ {module_path} - imports OK")
        return True
    except ImportError as e:
        print(f"✗ {module_path} - ImportError: {e}")
        return False
    except SyntaxError as e:
        print(f"✗ {module_path} - SyntaxError: {e}")
        return False
    except Exception as e:
        print(f"✗ {module_path} - Error: {e}")
        return False


def main():
    """Run verification on all src modules."""
    src_dir = os.path.join(os.path.dirname(__file__), '..', 'src')
    
    # Walk all Python files
    for root, dirs, files in os.walk(src_dir):
        # Skip __pycache__
        if '__pycache__' in root:
            continue
            
        for f in files:
            if f.endswith('.py'):
                filepath = os.path.join(root, f)
                verify_module(filepath)
    
    # Check test files too
    test_dir = os.path.join(os.path.dirname(__file__), '..', 'tests')
    if os.path.exists(test_dir):
        print("\n--- Testing files ---")
        for root, dirs, files in os.walk(test_dir):
            if '__pycache__' in root:
                continue
            for f in files:
                if f.endswith('.py'):
                    filepath = os.path.join(root, f)
                    verify_module(filepath)
    
    print("\nVerification complete.")


if __name__ == "__main__":
    main()