#!/usr/bin/env python3
"""misracheck: MISRA C:2012 checks and unit test generation for C99 projects."""

import sys

if sys.version_info < (3, 7):
    sys.exit("misracheck needs Python 3.7 or newer")

from misra.cli import main      # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
