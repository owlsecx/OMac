from __future__ import annotations

import sys

from .cli import build_parser, run_cli
from .colours import C, color
from .interactive import main_menu
from .ui_primitives import alert

def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()

    # Interactive mode if called with no args
    has_any = any([
        args.interface, args.mac, args.list, args.check, args.ghost,
        args.rotate, args.burn, args.restore, args.analyze, args.scan,
        args.monitor, args.history is not None, args.export, args.profile,
        args.version, args.help, getattr(args, "dry_run", False),
        getattr(args, "permanent", None) is not None,
    ])
    if not has_any:
        try:
            main_menu()
        except KeyboardInterrupt:
            print(color("\n\n  [!] Interrupted. Exiting ...\n", C.YELLOW))
            sys.exit(0)
        except EOFError:
            print(color("\n\n  [✔] Goodbye!  —  owlsec.org\n", C.GREEN + C.BOLD))
            sys.exit(0)
    else:
        try:
            run_cli(args)
        except KeyboardInterrupt:
            print(color("\n\n  [!] Interrupted. Exiting ...\n", C.YELLOW))
            sys.exit(0)
        except PermissionError:
            alert("Permission denied — run with sudo.", "HIGH")
            sys.exit(1)
        except Exception as e:
            alert(f"Critical error: {e}", "HIGH")
            if "--verbose" in sys.argv:
                import traceback
                traceback.print_exc()
            sys.exit(1)
