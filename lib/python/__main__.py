"""Entry point of the Python versions of the run plot scripts, run as
python $SOLPSTOP/lib/python --run-plot NAME ARGS

by the launchers scripts/NAME.py (run_plots).

Any Python 3 syntax up to the requirements check, so that an old
interpreter still prints the requirements message.
"""

import os
import sys

if not __package__:
    # run as a directory or file: load this directory as the package
    # solpspy, and not its modules as top-level modules
    import importlib.util
    _here = os.path.dirname(os.path.realpath(__file__))
    sys.path = [p for p in sys.path
                if os.path.realpath(p or ".") != _here]
    _spec = importlib.util.spec_from_file_location(
        "solpspy", os.path.join(_here, "__init__.py"),
        submodule_search_locations=[_here])
    sys.modules["solpspy"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["solpspy"])

from solpspy import requirements  # noqa: E402


def main(argv=None):
    words = sys.argv[1:] if argv is None else list(argv)
    if words[:1] != ["--run-plot"] or len(words) < 2:
        sys.stderr.write("usage: python %s --run-plot NAME ARGS\n"
                         % os.path.dirname(os.path.realpath(__file__)))
        return 2
    requirements.NAME = words[1] + ".py"
    requirements.reexec_with_session_python()
    from solpspy import run_plots
    return run_plots.main(words[1:])

if __name__ == "__main__":
    sys.exit(main())
