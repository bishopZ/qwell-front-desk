"""python -m frontdesk serve   start the dashboard on http://127.0.0.1:8788"""

import sys

from . import python_problem


def main(argv=None):
    problem = python_problem()
    if problem:
        print(problem)
        return 1
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else "serve"
    if cmd == "serve":
        from .server import serve
        serve()
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
