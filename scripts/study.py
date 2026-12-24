"""Portable two-step workflow. JSON on stdout, actionable failures on stderr."""
import argparse
import json
import subprocess
import sys

if __package__:
    from . import preflight
else:
    import preflight


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    preflight.commands(sub)
    for name in ('fieldwork', 'knowledge', 'history', 'inventory', 'ledgers', 'comparison', 'demo'):
        import importlib
        module = importlib.import_module(f'{__package__}.{name}' if __package__ else name)
        module.commands(sub)
    args = vars(parser.parse_args(argv))
    fn = args.pop('fn')
    result = fn(**args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ImportError,
            subprocess.SubprocessError) as error:
        message = '外部命令执行失败，检查设备连接' if isinstance(
            error, subprocess.SubprocessError) else str(error)
        sys.exit('未完成 · ' + message)
