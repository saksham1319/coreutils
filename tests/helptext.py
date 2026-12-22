"""Our help text is our own wording, so it is not compared with GNU's."""


def outline(stdout: bytes) -> bytes:
    """Standard output with a help message reduced to the fact that it is one."""
    return b'<help>' if stdout.startswith(b'Usage: ') else stdout
