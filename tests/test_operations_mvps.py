"""Regression tests for imported operations tools using only temporary fixtures."""
import importlib.util
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
for name in ('compose-guardian', 'restore-proof'):
    sys.path.insert(0, str(ROOT / 'mvps' / name / 'src'))

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_') + '_checks', ROOT / 'mvps' / name / 'tests' / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class OperationsRegression(unittest.TestCase):
    """Execute the seven retained source assertions, without pretending to run pytest."""

def wrap(function):
    def check(self):
        with tempfile.TemporaryDirectory() as directory:
            if function.__code__.co_argcount:
                function(pathlib.Path(directory))
            else:
                function()
    return check

for name, filename in [('compose-guardian', 'test_rules.py'), ('restore-proof', 'test_core.py')]:
    module = load(name, filename)
    for key in dir(module):
        if key.startswith('test_'):
            setattr(OperationsRegression, 'test_' + name.replace('-', '_') + '_' + key[5:], wrap(getattr(module, key)))

if __name__ == '__main__':
    unittest.main()
