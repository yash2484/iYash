"""Rate limiter middleware — Phase 2: slowapi integration."""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
