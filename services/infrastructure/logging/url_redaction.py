"""
URL Parameter Redaction Filter for Logging

Security measure to prevent sensitive data (API keys, tokens) from being logged
when passed as URL query parameters.

Created: 2026-01-17
Issue: Security incident - Gemini API key leaked via httpx INFO logs
"""

import json
import logging
import re
from typing import Any, List, Pattern

from services.infrastructure.logging import secret_shapes as _SHAPES


class URLRedactionFilter(logging.Filter):
    """
    Logging filter that redacts sensitive URL parameters from log messages.

    Redacts query parameters matching patterns like:
    - key=VALUE
    - api_key=VALUE
    - apikey=VALUE
    - token=VALUE
    - secret=VALUE
    - password=VALUE
    - auth=VALUE
    - bearer=VALUE
    - access_token=VALUE
    - client_secret=VALUE

    Example:
        Before: https://api.example.com/v1?key=AIzaSyD123abc&other=value
        After:  https://api.example.com/v1?key=[REDACTED]&other=value
    """

    # Patterns for sensitive URL parameters (case-insensitive)
    SENSITIVE_PARAM_PATTERNS: List[str] = [
        r"key=",
        r"api_key=",
        r"apikey=",
        r"api-key=",
        r"token=",
        r"access_token=",
        r"refresh_token=",
        r"secret=",
        r"client_secret=",
        r"password=",
        r"passwd=",
        r"auth=",
        r"authorization=",
        r"bearer=",
        r"credential=",
        r"credentials=",
    ]

    # #2362 (Arch, 2026-11-12): an OAuth callback's ``code`` and ``state``. Matched only
    # as query parameters (straight after ``?`` or ``&``), so ``status_code=200`` in an
    # ordinary line survives.
    QUERY_ONLY_PARAMS: List[str] = ["code", "state"]

    # Issue 2640: header names whose value is a credential, matched in the colon form
    # (``Name: value`` or ``"Name": "value"``). "authorization" also matches
    # "Proxy-Authorization".
    # Issue 2661 (HOST): "x-auth-token" and "x-access-token" carry a session token.
    SENSITIVE_HEADER_NAMES: List[str] = [
        "authorization",
        "x-api-key",
        "api-key",
        "x-auth-token",
        "x-access-token",
    ]
    # What a line becomes when the 2640 steps fail on it (see ``redact_message``).
    UNCHECKED_LINE = "[REDACTED: this log line could not be checked for secrets]"

    # Issue 2801 (Arch, 2026-12-24): a database error's detail lines. Postgres adds
    # ``DETAIL:``, ``HINT:`` and ``CONTEXT:`` lines to an error, and they can repeat
    # the row being written. The label is kept and everything it says is cut. This
    # rule lives here, where the filter reads it; it is not in ``secret_shapes``,
    # which the commit-time scanner reads, so the scanner does not flag prose.
    DATABASE_DETAIL_MARKER = "[REDACTED: database detail]"
    _DETAIL_LABEL = r"\b(?:DETAIL|HINT|CONTEXT):[ \t]"
    # Issue 2801 row 1c: an error's first line can quote the value it could not
    # read. Postgres writes ``invalid input syntax for type uuid: "<value>"`` and
    # ``invalid input value for enum <type>: "<value>"``; the driver writes
    # ``invalid input for query argument $1: '<value>' (<why>)`` before the query is
    # sent. The words up to the colon are kept and what follows is cut.
    _VALUE_LABEL = (
        r"invalid input (?:syntax for type|value for enum) [^:\r\n\"]{1,80}: "
        r"|invalid input for query argument \$\d+: "
        # The driver's own UUID reader, the cause chained under the line above.
        r"|invalid UUID "
        # Row 1d: Python's own conversion errors quote the value they could not
        # read. Each label is the interpreter's whole set phrase. ``time data`` is
        # followed by the value and then the phrase, so it is a label only when the
        # phrase follows on the same line (strptime writes the value escaped, so
        # the message is one line).
        r"|invalid literal for int\(\) with base \d+: "
        r"|could not convert string to float: "
        r"|Invalid isoformat string: "
        r"|unconverted data remains: "
        r"|time data (?=[^\r\n]*? does not match format )"
    )
    # Row 1e: an enum's own error writes the value first, ``'<value>' is not a valid
    # <EnumName>``. The quoted run directly before the phrase is cut; the phrase and
    # the enum's name stay. In a rendered JSON line a backslash is written twice and
    # a double quote is written with a backslash.
    _ENUM_PHRASE = r"(?= is not a valid )"
    _ENUM_PLAIN = r"(?:'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")" + _ENUM_PHRASE
    _ENUM_IN_JSON = (
        r"(?:'(?:\\\\(?:\\.|[^\\])|\\.|[^'\\\"])*'"
        r"|\\\"(?:\\\\(?:\\.|[^\\])|[^\\\"])*\\\")" + _ENUM_PHRASE
    )
    # Where a detail ends: the next line the driver or the traceback writes itself.
    # A detail can hold a row's own line breaks, so the end of the line is not the
    # end of the detail; without one of these, the cut runs to the end of the text.
    _DETAIL_END = (
        r"(?:\[SQL:|\[parameters:|\(Background on this error|Traceback \(most recent call last\)"
        r"|The above exception was|During handling of the above)"
    )

    # Scheme words kept in front of a masked header value (lower case).
    AUTH_SCHEMES = frozenset({"bearer", "basic", "digest", "token", "negotiate", "apikey"})

    # Compiled regex pattern for efficient matching
    # Matches: param_name=value (where value continues until & or end of string/whitespace)
    _redaction_pattern: Pattern = None

    def __init__(self, name: str = ""):
        super().__init__(name)
        self._compile_pattern()

    def _compile_pattern(self) -> None:
        """Compile the regex pattern for URL parameter redaction."""
        # Build alternation of all sensitive parameter names
        param_names = "|".join(self.SENSITIVE_PARAM_PATTERNS)
        # Match: (param_name=)(value until & or whitespace or end)
        # The value can contain any characters except & and whitespace
        # #2350 (Arch, 2026-11-13): the lookahead makes redaction idempotent. A line can
        # pass through this more than once (the evidence logger redacts a value, then the
        # logger's and the handler's filters run over the finished JSON line). Without it
        # the second pass matched ``[REDACTED]",`` and ate the closing quote and comma.
        # Do not add ``"`` to the excluded value characters: ``key="abc"`` would then keep
        # its value.
        # The marker counts as "already redacted" only when a delimiter or the end of
        # the text follows it, so ``key=[REDACTED]abc`` (text a caller wrote) is still
        # redacted whole, as it was before the lookahead (Arch, 2026-11-13).
        done = r"(?!\[REDACTED\](?:[&\s\"',;)\]}\\]|$))"
        self._redaction_pattern = re.compile(rf"({param_names}){done}([^&\s]+)", re.IGNORECASE)
        query_only = "|".join(self.QUERY_ONLY_PARAMS)
        self._query_only_pattern = re.compile(
            rf"([?&](?:{query_only})=){done}([^&\s]+)", re.IGNORECASE
        )
        # Issue 2640: three more forms a secret takes in a log line.
        # 1. A header written with a colon, with or without a scheme word, bare or as a
        #    JSON pair: the value is masked and the name and scheme are kept.
        header_names = "|".join(self.SENSITIVE_HEADER_NAMES)
        self._header_pattern = re.compile(
            rf"((?:{header_names})[\"']?\s*:\s*[\"']?)" r"([^\s\"',;]+)(?:([ \t]+)([^\s\"',;]+))?",
            re.IGNORECASE,
        )
        # Issue 2661 (HOST): a cookie header holds several ``name=value`` pairs, so it
        # has its own rule: the header's whole value is taken and every pair's value in
        # it is masked. "cookie" also matches "Set-Cookie".
        # The value ends at a quote only when the header itself opened one (a JSON or
        # dict pair): then it runs to that same quote, with backslash escapes read as
        # part of it. A plain header runs to the end of the line, because a cookie value
        # may itself be wrapped in quotes (Arch, 2026-12-12).
        self._cookie_pattern = re.compile(
            r"(?P<lead>(?<![A-Za-z])(?:set-)?cookie[\"']?\s*:\s*)"
            r"(?:(?P<quote>[\"'])(?P<quoted>(?:\\.|(?!(?P=quote))[^\r\n\\])*)"
            r"|(?P<plain>[^\r\n\"'][^\r\n]*))",
            re.IGNORECASE,
        )
        # One pair's value: wrapped in quotes (closed or not), or a run up to the next
        # separator.
        self._cookie_pair_value = re.compile(r"=[ \t]*(?:\"[^\"\r\n]*\"?|'[^'\r\n]*'?|[^;,\s]+)")
        # 2. A bearer value anywhere. Sixteen characters or more, so "bearer token" in
        #    prose is left alone.
        self._bearer_pattern = re.compile(
            r"(\bBearer[ \t]+)([A-Za-z0-9._~+/=-]{16,})", re.IGNORECASE
        )
        # 3. A token's own shape, wherever it appears: the shapes the credential guards
        #    refuse in a committed file.
        self._shape_patterns = (_SHAPES.PREFIXED_KEY, _SHAPES.EXTRA_KEY)
        # Issue 2801: a database detail, in plain text (real line breaks) and inside a
        # rendered JSON line (line breaks written as backslash-n; the string's closing
        # quote also ends the detail, so the rest of the JSON line survives).
        # There the label follows the letter n of a written line break, so a word
        # boundary alone would miss it.
        self._detail_plain = re.compile(
            rf"({self._DETAIL_LABEL}|{self._VALUE_LABEL}).*?(?=\r?\n{self._DETAIL_END}|\Z)",
            re.DOTALL,
        )
        self._detail_in_json = re.compile(
            rf"((?:(?<=\\n)|\b)(?:DETAIL|HINT|CONTEXT):[ \t]|{self._VALUE_LABEL})"
            rf"(?:\\.|[^\"\\])*?(?=\\n{self._DETAIL_END}|\"|\Z)",
            re.DOTALL,
        )
        self._enum_plain = re.compile(self._ENUM_PLAIN, re.DOTALL)
        self._enum_in_json = re.compile(self._ENUM_IN_JSON, re.DOTALL)

    def redact_message(self, message: str) -> str:
        """
        Redact sensitive URL parameters from a message string.

        Args:
            message: The log message to redact

        Returns:
            Message with sensitive parameter values replaced with [REDACTED]
        """
        if not message:
            return message

        # Replace all matches with param_name=[REDACTED]
        redacted = self._redaction_pattern.sub(r"\1[REDACTED]", str(message))
        redacted = self._query_only_pattern.sub(r"\1[REDACTED]", redacted)
        try:
            redacted = self._header_pattern.sub(self._mask_header, redacted)
            redacted = self._cookie_pattern.sub(self._mask_cookie, redacted)
            redacted = self._bearer_pattern.sub(r"\1[REDACTED]", redacted)
            for pattern in self._shape_patterns:
                redacted = pattern.sub(self._mask_shape, redacted)
            redacted = self._cut_database_detail(redacted)
        except Exception:
            # HOST, 2026-12-12: these steps must never raise and never let a line through
            # unchecked. A line they could not check is replaced whole by a fixed marker:
            # the record is still written, and nothing in it can be a secret.
            return self.UNCHECKED_LINE
        return redacted

    _CUT_HINTS = (
        "DETAIL:",
        "HINT:",
        "CONTEXT:",
        "invalid input ",
        "invalid UUID ",
        "invalid literal for int() with base ",
        "could not convert string to float: ",
        "Invalid isoformat string: ",
        "unconverted data remains: ",
        " does not match format ",
        " is not a valid ",
    )

    def _cut_database_detail(self, text: str) -> str:
        """Issue 2801: ``DETAIL:  Failing row contains (...)`` becomes the label and a
        fixed marker, and so does a value quoted in an error's first line. Running it
        again changes nothing.

        The JSON form is used only for a line that parses as a JSON object or list
        (row 1c): a leading brace alone does not make a line JSON.
        """
        if not any(hint in text for hint in self._CUT_HINTS):
            return text
        is_json = self._is_json_line(text)
        pattern = self._detail_in_json if is_json else self._detail_plain
        text = pattern.sub(lambda m: m.group(1) + self.DATABASE_DETAIL_MARKER, text)
        enum_pattern = self._enum_in_json if is_json else self._enum_plain
        return enum_pattern.sub(self.DATABASE_DETAIL_MARKER, text)

    @staticmethod
    def _is_json_line(text: str) -> bool:
        stripped = text.strip()
        if not stripped.startswith(("{", "[")):
            return False
        try:
            return isinstance(json.loads(stripped), (dict, list))
        except ValueError:
            return False

    def _mask_header(self, match: "re.Match[str]") -> str:
        """``Name: value`` or ``Name: scheme value``. A known scheme word is kept and the
        token after it masked. Anything else in first place is the value and is masked;
        a long token after it is masked too, so an unknown scheme does not uncover its
        value. Short words after the value are prose and stay."""
        lead, first, gap, second = match.group(1), match.group(2), match.group(3), match.group(4)
        if first.lower() in self.AUTH_SCHEMES:
            if second is None:
                return match.group(0)
            return f"{lead}{first}{gap}[REDACTED]"
        if second is not None and len(second) >= 16:
            return f"{lead}[REDACTED]{gap}[REDACTED]"
        return f"{lead}[REDACTED]{gap or ''}{second or ''}"

    # ``Set-Cookie`` flags that carry no value. Every other part without an ``=`` is
    # treated as a value (HOST, 2026-12-12).
    COOKIE_FLAGS = frozenset({"httponly", "secure", "partitioned"})

    def _mask_cookie(self, match: "re.Match[str]") -> str:
        """``Cookie: a=1; b=2``: every pair keeps its name and loses its value. A part
        with no ``=`` is a bare value and is masked whatever its length (HOST: a short
        bare value can be a session token; over-masking a rare line of prose is the safe
        side). Anything after the header on the same line is treated as part of it."""
        lead = match.group("lead")
        if match.group("quote") is not None:
            lead += match.group("quote")
            value = match.group("quoted")
        else:
            value = match.group("plain")
        # Pairs first: this also consumes quoted values, so the split below is safe.
        value = self._cookie_pair_value.sub("=[REDACTED]", value)
        parts = []
        for part in value.split(";"):
            bare = part.strip()
            if not bare or "=" in bare or bare.lower() in self.COOKIE_FLAGS:
                parts.append(part)
            else:
                parts.append(part.replace(bare, "[REDACTED]", 1))
        return lead + ";".join(parts)

    @staticmethod
    def _mask_shape(match: "re.Match[str]") -> str:
        """A token-shaped run becomes the marker, unless it is a log event name (the
        guards' own rule: no digit and no upper-case letter anywhere)."""
        found = match.group(0)
        return found if _SHAPES.is_identifier(found) else "[REDACTED]"

    def filter(self, record: logging.LogRecord) -> bool:
        """
        Filter method called by logging framework.

        A record with arguments keeps them, each string argument redacted in place,
        whenever that leaves nothing more to redact in the finished line (see
        ``_keep_arguments_redacted``; a formatter that reads ``record.args`` needs
        them). Otherwise, as the fallback, the format string and its arguments are
        merged, the result is redacted and stored as the record's message, and the
        arguments are cleared. Always returns True (the record goes through, redacted).

        #2362: this used to redact ``record.msg`` and each string argument
        separately. A format string such as ``"lookup key=%s failed"`` then lost its
        placeholder (``key=[REDACTED]``), and merging the arguments raised
        ``TypeError: not all arguments converted``, so the line was lost. It also
        could not redact a value split between the format string and an argument
        (``"token=%s"`` with the value as the argument). Never raises: a filter that
        raised would take the log call's caller down with it.
        """
        self._redact_exception_text(record)
        try:
            message = record.getMessage()
        except Exception:
            # A malformed format string or arguments. Left alone, the handler would
            # print the raw message and arguments in its formatting-error report,
            # unredacted (Arch, 2026-11-12). So build one line from both, redact it, and
            # clear the arguments: the line is written, redacted, and nothing is lost.
            try:
                raw = f"{record.msg} (log arguments could not be merged: {record.args!r})"
                record.msg = self.redact_message(raw)
                record.args = None
            except Exception:  # pragma: no cover - redaction must never break logging
                record.msg = "[log record could not be rendered or redacted]"
                record.args = None
            return True
        try:
            if record.args and self._keep_arguments_redacted(record):
                return True
            redacted = self.redact_message(message)
            if redacted != message or record.args:
                record.msg = redacted
                record.args = None
        except Exception:
            # HOST, 2026-12-12 (issue 2640): a record that could not be checked is not
            # written as it came. It is written as the fixed marker, so the line is not
            # lost and nothing in it can be a secret. Never raises.
            record.msg = self.UNCHECKED_LINE
            record.args = None
        return True

    def _redact_exception_text(self, record: logging.LogRecord) -> None:
        """Issue 2801: the exception and stack text go through the same redaction as
        the message.

        The exception is formatted here, redacted, and kept in ``record.exc_text``;
        ``record.exc_info`` is cleared. Text already in ``record.exc_text`` and
        ``record.stack_info`` is redacted too, and a second pass changes nothing.
        Never raises: text that could not be checked becomes the fixed marker.
        """
        try:
            exc_info = getattr(record, "exc_info", None)
            if exc_info:
                if not getattr(record, "exc_text", None):
                    if not isinstance(exc_info, tuple):
                        raise TypeError("exc_info is not an exception triple")
                    record.exc_text = logging.Formatter().formatException(exc_info)
                record.exc_info = None
            exc_text = getattr(record, "exc_text", None)
            if exc_text:
                record.exc_text = self.redact_message(str(exc_text))
            stack_info = getattr(record, "stack_info", None)
            if stack_info:
                record.stack_info = self.redact_message(str(stack_info))
        except Exception:
            record.exc_info = None
            record.exc_text = self.UNCHECKED_LINE
            record.stack_info = None

    def _keep_arguments_redacted(self, record: logging.LogRecord) -> bool:
        """Redact each string argument in place and keep the arguments, when that is
        enough. Returns False when the record must be merged instead.

        2026-11-13: merging every record that had arguments set ``record.args`` to
        ``None``, and a formatter that reads the arguments failed on it. uvicorn's
        access formatter unpacks five of them, so every request wrote a logging-error
        traceback in place of its access line (served on beta from ``d5905b6946``).

        Keeping the arguments is safe only when the finished line holds nothing more
        to redact. So: redact the string arguments, merge a copy, and redact that. If
        the merged line changes, a value is split between the format string and an
        argument (``"token=%s"``), or sits in a non-string argument, and the caller
        merges as before. The format string itself is never redacted separately (that
        was #2362's lost-placeholder bug).
        """
        args = record.args
        if isinstance(args, tuple):
            kept: Any = tuple(self.redact_message(a) if isinstance(a, str) else a for a in args)
        elif isinstance(args, dict):
            kept = {
                k: (self.redact_message(v) if isinstance(v, str) else v) for k, v in args.items()
            }
        else:
            return False
        try:
            merged = str(record.msg) % kept
        except Exception:
            return False
        if self.redact_message(merged) != merged:
            return False
        record.args = kept
        return True


def install_url_redaction_filter(logger_names: List[str] = None) -> None:
    """
    Install the URL redaction filter on specified loggers.

    If no logger names provided, installs on common HTTP client loggers:
    - httpx
    - httpcore
    - urllib3
    - requests
    - aiohttp

    Args:
        logger_names: Optional list of logger names to filter.
                     If None, uses default HTTP client loggers.
    """
    if logger_names is None:
        logger_names = [
            "httpx",
            "httpcore",
            "urllib3",
            "requests",
            "aiohttp",
            "aiohttp.client",
        ]

    redaction_filter = URLRedactionFilter()

    for name in logger_names:
        logger = logging.getLogger(name)
        # Check if filter already installed to avoid duplicates
        if not any(isinstance(f, URLRedactionFilter) for f in logger.filters):
            logger.addFilter(redaction_filter)


def install_root_redaction_filter() -> None:
    """
    Install the URL redaction filter on the root logger AND on every handler.

    A filter on a logger applies only to records logged ON that logger; a record from
    any other logger reaches the root's handlers without passing the root logger's
    filters (#2362: until 2026-11-12 this function attached to the root logger alone,
    and a child logger's line kept its ``key=`` value). A handler's filters see every
    record the handler emits, so the coverage lives there. The root-logger filter is
    kept for records logged directly on the root before any handler exists.
    """
    redaction_filter = URLRedactionFilter()
    root_logger = logging.getLogger()

    # Check if filter already installed to avoid duplicates
    if not any(isinstance(f, URLRedactionFilter) for f in root_logger.filters):
        root_logger.addFilter(redaction_filter)
    install_handler_redaction_filter()


def _all_handlers() -> List[tuple]:
    """(owner name, handler) for the root's handlers and every other logger's own
    handlers (a non-propagating logger such as uvicorn's writes only through its own)."""
    found = [("root", h) for h in logging.getLogger().handlers]
    for name, obj in list(logging.root.manager.loggerDict.items()):
        if isinstance(obj, logging.Logger):
            found.extend((name, h) for h in obj.handlers)
    return found


def install_handler_redaction_filter() -> List[str]:
    """Put the redaction filter on every logging handler that exists right now (#2362).

    Call it after anything that creates handlers: ``logging.basicConfig``, and
    ``uvicorn.Config(...)``, which builds the ``uvicorn`` and ``uvicorn.access``
    handlers. Idempotent. Returns the owner name of each handler it added a filter to.
    """
    added: List[str] = []
    for owner, handler in _all_handlers():
        if not any(isinstance(f, URLRedactionFilter) for f in handler.filters):
            handler.addFilter(URLRedactionFilter())
            added.append(owner)
    return added


def handlers_without_redaction() -> List[str]:
    """Owner names of handlers that do not carry the filter. Empty is the goal."""
    return [
        owner
        for owner, handler in _all_handlers()
        if not any(isinstance(f, URLRedactionFilter) for f in handler.filters)
    ]


class RedactionAtStartup:
    """ASGI wrapper: re-run the handler install once the app's startup has finished.

    #2362 (Arch, 2026-11-12): a handler created during startup, after the entry point's
    own install, would otherwise be left without the filter. The install is idempotent,
    so running it again at the end of startup costs nothing. It runs when the wrapped
    app reports ``lifespan.startup.complete``, and passes every message through.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "lifespan":
            await self.app(scope, receive, send)
            return

        async def send_and_install(message):
            if message.get("type") == "lifespan.startup.complete":
                try:
                    install_handler_redaction_filter()
                except Exception:  # pragma: no cover - never block startup on this
                    pass
            await send(message)

        await self.app(scope, receive, send_and_install)
