from . import sqli  # noqa: F401  (registra as regras em REGRAS)
from . import hash as _hash  # noqa: F401  (HASH001)
from . import weakrand as _weakrand  # noqa: F401  (WEAKRAND001)
from . import crypto as _crypto  # noqa: F401  (CRYPTO001)
from . import cookie as _cookie  # noqa: F401  (COOKIE001)
from . import cmdi as _cmdi  # noqa: F401  (CMDI001)
from . import pathtraver as _pathtraver  # noqa: F401  (PATH001)
from . import ldapi as _ldapi  # noqa: F401  (LDAPI001)
from .base import REGRAS, Regra, selecionar  # noqa: F401
