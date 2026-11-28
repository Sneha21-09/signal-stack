"""Offline helper: runs the network-free tests without pytest (stubs only modules absent from the sandbox).
Usage: cd backend && python ../scripts/run_pure_tests.py test_core"""
import sys, types, importlib
sys.path.insert(0, "."); sys.path.insert(0, "../tests/backend")
for name, attrs in {"pydantic_settings": {"BaseSettings": type("BaseSettings", (), {}), "SettingsConfigDict": dict},
                    "httpx": {"Client": object, "HTTPError": Exception}}.items():
    try: importlib.import_module(name)
    except ImportError:
        m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m
mod = importlib.import_module(sys.argv[1]); fails = 0
for n in dir(mod):
    if n.startswith("test_"):
        try: getattr(mod, n)(); print("PASS", n)
        except Exception as e:
            import traceback; fails += 1; print("FAIL", n); traceback.print_exc()
sys.exit(fails)
