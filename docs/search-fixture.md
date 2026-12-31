# Search-only mailbox fixture

The production entry point stays unchanged. Build a separate test RPC app
from a single search_tool with an asynchronous synthetic page provider
and an authorization callback. The provider wraps the original search content
in a result field and may supply a private nextPageToken. The only allowed
query is subject:fixture-green. Two pages of two results share a one-second
deadline. Withdrawal, throttling, malformed data or unfinished traversal
produce an error. Repeated identifiers count once.

Run `python -m pytest -q tests/test_mail_search_fixture.py` with dev dependencies.
The tests deny token access, sending and network connects during legacy and
in-process RPC comparisons. A separate paired job uses a test-only FastMCP
bridge for Inspector and MatrixLab since the application's /rpc endpoint is
a different protocol. Only a count, match and completion flag leave a
successful search. This synthetic check establishes no real Gmail access.

Discard the isolated app to roll back. Never mount this profile with the
normal tools, provide real credentials or persist test reports as public proof.
