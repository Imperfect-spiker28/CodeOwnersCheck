import importlib


def test_init_has_version() -> None:
    if 'codeownerscheck':
        mod = importlib.import_module('codeownerscheck')
        assert hasattr(mod, '__version__')
