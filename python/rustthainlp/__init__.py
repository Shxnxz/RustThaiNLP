"""Rust ports of PyThaiNLP hot loops, output-identical to PyThaiNLP.

Each port is exposed under the task name the harness uses (``longest``,
``etcc``, ``pos_tag``, ``han_solo``, ``crfcut``, ``spell_correct``) once it
exists in the compiled ``_rustthainlp`` module.
"""

from rustthainlp._rustthainlp import *  # noqa: F401,F403
from rustthainlp._rustthainlp import __version__  # noqa: F401
