"""Allow running as `python -m proj2`."""

import sys

from .cli import main

sys.exit(main())
