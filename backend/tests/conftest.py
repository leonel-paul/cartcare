"""Settings shared by all tests. pytest loads this file before the tests."""

import os

# Tests must never touch the real database. This address wins over the one in .env, and
# nothing listens on port 1, so any attempt to connect fails straight away.
os.environ["DATABASE_URL"] = "postgresql://test:test@localhost:1/test"
