"""
Regex Toolkit Plugin for Jarvis AI OS

Provides pattern matching, find all matches, replace with groups,
pattern validation, common patterns library, and match explanation.

Capabilities:
- match: Check if pattern matches string
- find_all: Find all matches
- find_first: Find first match
- replace: Replace matches with replacement string
- replace_with_groups: Replace using group references
- split: Split string by pattern
- validate: Validate regex pattern syntax
- get_common_patterns: Get common regex patterns library
- explain: Explain what a regex pattern does
- extract_groups: Extract named groups
"""

import re
from typing import Dict, Any, Optional, List, Match
from dataclasses import dataclass, field

from ..plugin_base import BasePlugin, PluginMetadata, PluginStatus

MAX_PATTERN = 2000
MAX_TEXT = 1_000_000
MAX_REPLACEMENT = 100_000
MAX_RESULT = 10_000_000
MAX_MATCHES = 100_000
MAX_ENTRIES = 1_000_000
MAX_CACHE = 10_000


@dataclass
class MatchInfo:
    """Information about a regex match."""
    text: str
    start: int
    end: int
    length: int
    groups: List[str]
    group_dict: Dict[str, str]


@dataclass
class RegexResult:
    """Result of a regex operation."""
    pattern: str
    input_text: str
    matches: List[MatchInfo]
    match_count: int
    success: bool
    error: Optional[str] = None


@dataclass
class ReplaceResult:
    """Result of a regex replace operation."""
    pattern: str
    input_text: str
    replacement: str
    result: str
    replacements_made: int
    success: bool
    error: Optional[str] = None


@dataclass
class ValidationResult:
    """Result of regex pattern validation."""
    pattern: str
    is_valid: bool
    error: Optional[str] = None
    error_position: Optional[int] = None
    flags: List[str] = field(default_factory=list)


@dataclass
class CommonPattern:
    """A common regex pattern from the library."""
    name: str
    pattern: str
    description: str
    category: str
    example: str = ""


class RegexPlugin(BasePlugin):
    """Regex toolkit plugin with matching, replacement, and utilities.

    Provides pattern matching, find all matches, replace with groups,
    pattern validation, common patterns library, and match explanation.

    Example:
        plugin = RegexPlugin()
        plugin.initialize()
        plugin.activate()

        result = plugin.find_all(r"\b\w+@\w+\.\w+\b", text)
        print(result.matches)
    """

    # Common regex patterns library
    COMMON_PATTERNS: List[CommonPattern] = [
        CommonPattern(
            name="email",
            pattern=r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            description="Matches email addresses",
            category="validation",
            example="user@example.com",
        ),
        CommonPattern(
            name="url",
            pattern=r"https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/[^\s]*)?",
            description="Matches HTTP/HTTPS URLs",
            category="validation",
            example="https://example.com/path",
        ),
        CommonPattern(
            name="ipv4",
            pattern=r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b",
            description="Matches IPv4 addresses",
            category="validation",
            example="192.168.1.1",
        ),
        CommonPattern(
            name="phone_us",
            pattern=r"\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",
            description="Matches US phone numbers",
            category="validation",
            example="(555) 123-4567",
        ),
        CommonPattern(
            name="phone_cn",
            pattern=r"1[3-9]\d{9}",
            description="Matches Chinese mobile phone numbers",
            category="validation",
            example="13812345678",
        ),
        CommonPattern(
            name="date_yyyy_mm_dd",
            pattern=r"\d{4}[-/](?:0[1-9]|1[0-2])[-/](?:0[1-9]|[12]\d|3[01])",
            description="Matches dates in YYYY-MM-DD or YYYY/MM/DD format",
            category="date_time",
            example="2024-01-15",
        ),
        CommonPattern(
            name="time_24h",
            pattern=r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?",
            description="Matches 24-hour time format",
            category="date_time",
            example="14:30:00",
        ),
        CommonPattern(
            name="time_12h",
            pattern=r"(?:0?[1-9]|1[0-2]):[0-5]\d\s*[APap][Mm]",
            description="Matches 12-hour time with AM/PM",
            category="date_time",
            example="2:30 PM",
        ),
        CommonPattern(
            name="credit_card",
            pattern=r"(?:\d[ -]*?){13,16}",
            description="Matches credit card numbers (basic pattern)",
            category="finance",
            example="4111-1111-1111-1111",
        ),
        CommonPattern(
            name="ssn_us",
            pattern=r"\d{3}-\d{2}-\d{4}",
            description="Matches US Social Security Numbers",
            category="identification",
            example="123-45-6789",
        ),
        CommonPattern(
            name="id_card_cn",
            pattern=r"[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx]",
            description="Matches Chinese ID card numbers (18 digits)",
            category="identification",
            example="110101199001011234",
        ),
        CommonPattern(
            name="postal_code_us",
            pattern=r"\d{5}(?:-\d{4})?",
            description="Matches US ZIP codes",
            category="location",
            example="12345-6789",
        ),
        CommonPattern(
            name="postal_code_cn",
            pattern=r"[1-9]\d{5}",
            description="Matches Chinese postal codes",
            category="location",
            example="100000",
        ),
        CommonPattern(
            name="html_tag",
            pattern=r"<([a-zA-Z][a-zA-Z0-9]*)\b[^>]*>(.*?)</\1>",
            description="Matches paired HTML tags",
            category="web",
            example="<div>content</div>",
        ),
        CommonPattern(
            name="hex_color",
            pattern=r"#(?:[0-9a-fA-F]{3}){1,2}\b",
            description="Matches hex color codes",
            category="web",
            example="#FF5733",
        ),
        CommonPattern(
            name="ip_port",
            pattern=r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?):\d{1,5}\b",
            description="Matches IP:port combinations",
            category="network",
            example="192.168.1.1:8080",
        ),
        CommonPattern(
            name="mac_address",
            pattern=r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}",
            description="Matches MAC addresses",
            category="network",
            example="00:1A:2B:3C:4D:5E",
        ),
        CommonPattern(
            name="uuid",
            pattern=r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
            description="Matches UUIDs",
            category="identification",
            example="550e8400-e29b-41d4-a716-446655440000",
        ),
        CommonPattern(
            name="currency",
            pattern=r"[$€£¥₹₽](?:\d{1,3}(?:[,.]\d{3})*|(?:\d+))(?:[.,]\d{2})?",
            description="Matches currency amounts with symbols",
            category="finance",
            example="$1,234.56",
        ),
        CommonPattern(
            name="hashtag",
            pattern=r"#\w+",
            description="Matches hashtag patterns",
            category="social",
            example="#technology",
        ),
        CommonPattern(
            name="mention",
            pattern=r"@\w+",
            description="Matches @mention patterns",
            category="social",
            example="@username",
        ),
        CommonPattern(
            name="word",
            pattern=r"\b\w+\b",
            description="Matches whole words",
            category="text",
            example="hello",
        ),
        CommonPattern(
            name="number",
            pattern=r"-?\d+(?:\.\d+)?",
            description="Matches integers and decimals",
            category="text",
            example="-123.45",
        ),
    ]

    def __init__(self) -> None:
        """Initialize the regex plugin."""
        metadata = PluginMetadata(
            name="regex",
            version="1.0.0",
            description="Regular expression toolkit with patterns library",
            author="Jarvis AI OS Team",
            categories=["text", "utility", "validation"],
            keywords=["regex", "regular expression", "pattern", "match", "validate"],
            requires_internet=False,
            dependencies=[],
        )
        super().__init__(metadata)

        self._pattern_cache: Dict[str, re.Pattern] = {}
        self._cache_size: int = 500

    # ==================== Lifecycle Methods ====================

    def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Initialize the regex plugin."""
        try:
            if config:
                cache_size = config.get("cache_size", 500)
                # b30: a garbage/huge cache_size crashed _compile
                # (len >= "x") or unbound the pattern cache.
                if type(cache_size) is not int \
                        or not 1 <= cache_size <= MAX_CACHE:
                    raise ValueError("cache_size out of range")
                self._cache_size = cache_size

            self._set_status(PluginStatus.INITIALIZED)
            return True
        except Exception as e:
            self._set_error(f"Initialization failed: {e}")
            return False

    def activate(self) -> bool:
        """Activate the regex plugin."""
        try:
            self._set_status(PluginStatus.ACTIVE)
            return True
        except Exception as e:
            self._set_error(f"Activation failed: {e}")
            return False

    def deactivate(self) -> bool:
        """Deactivate the regex plugin."""
        try:
            self._set_status(PluginStatus.INACTIVE)
            return True
        except Exception as e:
            self._set_error(str(e))
            return False

    def shutdown(self) -> bool:
        """Shut down the regex plugin."""
        try:
            self._pattern_cache.clear()
            self._set_status(PluginStatus.SHUTDOWN)
            return True
        except Exception as e:
            self._set_error(str(e))
            return False

    def get_capabilities(self) -> List[str]:
        """Return the list of capabilities."""
        return [
            "match",
            "find_all",
            "find_first",
            "replace",
            "replace_with_groups",
            "split",
            "validate",
            "get_common_patterns",
            "get_pattern_by_name",
            "explain",
            "extract_groups",
            "finditer",
        ]

    # ==================== Regex Methods ====================

    def match(
        self,
        pattern: str,
        text: str,
        flags: int = 0,
    ) -> bool:
        """Check if a pattern matches the entire text (from start).

        Args:
            pattern: Regex pattern string.
            text: Text to match against.
            flags: Regex flags (re.IGNORECASE, re.MULTILINE, etc.).

        Returns:
            True if the pattern matches from the start of the text.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._check_text(text)
            compiled = self._compile(pattern, flags)
            return bool(compiled.match(text))
        except re.error:
            return False

    def find_first(
        self,
        pattern: str,
        text: str,
        flags: int = 0,
    ) -> Optional[MatchInfo]:
        """Find the first match of a pattern in text.

        Args:
            pattern: Regex pattern string.
            text: Text to search in.
            flags: Regex flags.

        Returns:
            MatchInfo for the first match, or None.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._check_text(text)
            compiled = self._compile(pattern, flags)
            m = compiled.search(text)
            if m:
                return self._match_to_info(m)
            return None
        except re.error:
            return None

    def find_all(
        self,
        pattern: str,
        text: str,
        flags: int = 0,
        max_matches: Optional[int] = None,
    ) -> RegexResult:
        """Find all matches of a pattern in text.

        Args:
            pattern: Regex pattern string.
            text: Text to search in.
            flags: Regex flags.
            max_matches: Maximum number of matches to return.

        Returns:
            RegexResult with all matches.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._check_text(text)
            compiled = self._compile(pattern, flags)
            if max_matches is not None and (
                    type(max_matches) is not int or max_matches < 0):
                raise re.error("max_matches must be a non-negative int")
            # b30: find_all materialised every match with all its
            # groups -- "()"*500 on 20k text built 10M group slots,
            # nested groups copy the same chars per group. Bound
            # match count, entry slots and copied chars; an
            # explicit in-cap max_matches still truncates as before.
            limit = MAX_MATCHES if max_matches is None \
                else min(max_matches, MAX_MATCHES)
            matches: List[MatchInfo] = []
            slots = chars = 0
            for i, m in enumerate(compiled.finditer(text)):
                if i >= limit:
                    if max_matches is not None \
                            and max_matches <= MAX_MATCHES:
                        break
                    raise re.error("too many matches")
                slots, chars = self._match_budget(m, slots, chars)
                matches.append(self._match_to_info(m))

            return RegexResult(
                pattern=pattern,
                input_text=text,
                matches=matches,
                match_count=len(matches),
                success=True,
            )
        except re.error as e:
            return RegexResult(
                pattern=pattern,
                input_text=text,
                matches=[],
                match_count=0,
                success=False,
                error=str(e),
            )

    def replace(
        self,
        pattern: str,
        text: str,
        replacement: str,
        flags: int = 0,
        count: int = 0,
    ) -> ReplaceResult:
        """Replace all matches with a replacement string.

        Args:
            pattern: Regex pattern string.
            text: Text to search in.
            replacement: Replacement string (supports \1, \g<name>).
            flags: Regex flags.
            count: Maximum replacements (0 = all).

        Returns:
            ReplaceResult with the modified text.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._check_text(text)
            compiled = self._compile(pattern, flags)
            if type(replacement) is not str \
                    or len(replacement) > MAX_REPLACEMENT:
                raise re.error("replacement too large")
            if type(count) is not int or count < 0:
                raise re.error("count must be a non-negative int")

            # Count replacements
            matches = list(compiled.finditer(text))
            num_replacements = len(matches) if count == 0 else min(count, len(matches))

            # b29: replacement amplification -- pattern "a" on
            # 100k text with a 100k replacement materialised a
            # 10GB result (MemoryError). Bound the result before
            # sub: plain replacement expands by its own length
            # per match; backrefs expand by group length, at
            # least two replacement chars per group reference.
            effective = matches[:num_replacements]
            if "\\" in replacement:
                max_group = max(
                    (len(g or "") for m in effective
                     for g in (m.group(0),) + m.groups()),
                    default=0)
                per_match = len(replacement) * (max_group // 2 + 1)
            else:
                per_match = len(replacement)
            if len(text) + num_replacements * per_match > MAX_RESULT:
                raise re.error("replacement result too large")

            result = compiled.sub(replacement, text, count=count)

            return ReplaceResult(
                pattern=pattern,
                input_text=text,
                replacement=replacement,
                result=result,
                replacements_made=num_replacements,
                success=True,
            )
        except re.error as e:
            return ReplaceResult(
                pattern=pattern,
                input_text=text,
                replacement=replacement,
                result=text,
                replacements_made=0,
                success=False,
                error=str(e),
            )

    def replace_with_groups(
        self,
        pattern: str,
        text: str,
        replacement_func,
        flags: int = 0,
    ) -> ReplaceResult:
        """Replace matches using a function that receives match groups.

        Args:
            pattern: Regex pattern string.
            text: Text to search in.
            replacement_func: Function that takes match groups dict and returns replacement.
            flags: Regex flags.

        Returns:
            ReplaceResult with the modified text.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._check_text(text)
            compiled = self._compile(pattern, flags)
            if not callable(replacement_func):
                raise re.error("replacement_func must be callable")
            count = 0

            produced = 0

            def replacer(m: Match) -> str:
                nonlocal count, produced
                count += 1
                groups = {
                    "match": m.group(0),
                    "groups": list(m.groups()),
                    "groupdict": m.groupdict(),
                    "start": m.start(),
                    "end": m.end(),
                }
                piece = replacement_func(groups)
                if type(piece) is not str:
                    raise re.error("replacement must be str")
                produced += len(piece)
                if produced > MAX_RESULT:
                    raise re.error("replacement result too large")
                return piece

            result = compiled.sub(replacer, text)
            if len(result) > MAX_RESULT:
                raise re.error("replacement result too large")

            return ReplaceResult(
                pattern=pattern,
                input_text=text,
                replacement="(function)",
                result=result,
                replacements_made=count,
                success=True,
            )
        except re.error as e:
            return ReplaceResult(
                pattern=pattern,
                input_text=text,
                replacement="(function)",
                result=text,
                replacements_made=0,
                success=False,
                error=str(e),
            )

    def split(
        self,
        pattern: str,
        text: str,
        flags: int = 0,
        maxsplit: int = 0,
    ) -> List[str]:
        """Split text by regex pattern.

        Args:
            pattern: Regex pattern to split on.
            text: Text to split.
            flags: Regex flags.
            maxsplit: Maximum number of splits (0 = unlimited).

        Returns:
            List of split string parts.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._check_text(text)
            compiled = self._compile(pattern, flags)
            if type(maxsplit) is not int or maxsplit < 0:
                raise re.error("maxsplit must be a non-negative int")
            # b30: split inserts every capturing group per split,
            # so group slots/copied chars amplify like find_all.
            # Pre-count within the same budgets before splitting.
            slots = chars = 0
            for i, m in enumerate(compiled.finditer(text)):
                if maxsplit and i >= maxsplit:
                    break
                slots, chars = self._match_budget(m, slots, chars)
            return compiled.split(text, maxsplit=maxsplit)
        except re.error:
            return [text]

    def validate(self, pattern: str) -> ValidationResult:
        """Validate a regex pattern syntax.

        Args:
            pattern: Regex pattern string to validate.

        Returns:
            ValidationResult with validity and error info.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._compile(pattern, 0)
            return ValidationResult(
                pattern=pattern,
                is_valid=True,
            )
        except re.error as e:
            return ValidationResult(
                pattern=pattern,
                is_valid=False,
                error=str(e),
                error_position=e.pos if hasattr(e, "pos") else None,
            )

    def extract_groups(
        self,
        pattern: str,
        text: str,
        flags: int = 0,
    ) -> List[Dict[str, Any]]:
        """Extract named groups from all matches.

        Args:
            pattern: Regex pattern with named groups.
            text: Text to search in.
            flags: Regex flags.

        Returns:
            List of dicts with named group values.
        """
        self._ensure_active()
        self._increment_call_count()

        try:
            self._check_text(text)
            compiled = self._compile(pattern, flags)
            results = []
            slots = chars = 0
            for m in compiled.finditer(text):
                if len(results) >= MAX_MATCHES:
                    raise re.error("too many matches")
                slots, chars = self._match_budget(m, slots, chars)
                results.append({
                    "full_match": m.group(0),
                    "groups": list(m.groups()),
                    "named_groups": m.groupdict(),
                    "start": m.start(),
                    "end": m.end(),
                })

            return results
        except re.error:
            return []

    # ==================== Patterns Library ====================

    def get_common_patterns(
        self,
        category: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """Get common regex patterns from the library.

        Args:
            category: Optional category filter.

        Returns:
            List of pattern info dicts.
        """
        self._ensure_active()
        self._increment_call_count()

        patterns = []
        for p in self.COMMON_PATTERNS:
            if category and p.category != category:
                continue
            patterns.append({
                "name": p.name,
                "pattern": p.pattern,
                "description": p.description,
                "category": p.category,
                "example": p.example,
            })
        return patterns

    def get_pattern_by_name(self, name: str) -> Optional[CommonPattern]:
        """Get a common pattern by name.

        Args:
            name: Pattern name.

        Returns:
            CommonPattern or None.
        """
        self._ensure_active()

        if type(name) is not str:
            return None
        for p in self.COMMON_PATTERNS:
            if p.name.lower() == name.lower():
                return p
        return None

    def explain(self, pattern: str) -> Dict[str, Any]:
        """Explain what a regex pattern does (basic explanation).

        Provides a breakdown of common regex components.

        Args:
            pattern: Regex pattern to explain.

        Returns:
            Dict with explanation and component breakdown.
        """
        self._ensure_active()
        self._increment_call_count()

        # b29: explain was the one op with no pattern cap; a
        # multi-MB pattern built a component dict per char.
        if type(pattern) is not str or len(pattern) > MAX_PATTERN:
            return {
                "pattern": pattern if type(pattern) is str else "",
                "length": len(pattern) if type(pattern) is str else 0,
                "components": [],
                "group_count": 0,
                "summary": "Pattern too large to explain",
                "error": "pattern too large",
            }

        components = []

        # Analyze common components
        i = 0
        while i < len(pattern):
            c = pattern[i]

            if c == "\\":
                if i + 1 < len(pattern):
                    next_c = pattern[i + 1]
                    explanations = {
                        "d": "digit (0-9)",
                        "D": "non-digit",
                        "w": "word character (a-z, A-Z, 0-9, _)",
                        "W": "non-word character",
                        "s": "whitespace",
                        "S": "non-whitespace",
                        "b": "word boundary",
                        "B": "non-word boundary",
                        "n": "newline",
                        "t": "tab",
                        "r": "carriage return",
                        ".": "literal dot",
                    }
                    if next_c in explanations:
                        components.append({
                            "position": i,
                            "token": f"\\{next_c}",
                            "meaning": explanations[next_c],
                        })
                        i += 2
                        continue
                i += 1
                continue

            if c == ".":
                components.append({"position": i, "token": ".", "meaning": "any character except newline"})
            elif c == "^":
                components.append({"position": i, "token": "^", "meaning": "start of string/line"})
            elif c == "$":
                components.append({"position": i, "token": "$", "meaning": "end of string/line"})
            elif c == "*":
                components.append({"position": i, "token": "*", "meaning": "zero or more of previous"})
            elif c == "+":
                components.append({"position": i, "token": "+", "meaning": "one or more of previous"})
            elif c == "?":
                components.append({"position": i, "token": "?", "meaning": "zero or one of previous (or lazy)"})
            elif c == "{":
                # Find closing brace
                end = pattern.find("}", i)
                if end > i:
                    quantifier = pattern[i:end+1]
                    components.append({
                        "position": i,
                        "token": quantifier,
                        "meaning": f"exact/range repetition: {quantifier}",
                    })
                    i = end + 1
                    continue
            elif c == "[":
                # Find closing bracket
                end = pattern.find("]", i)
                if end > i:
                    char_class = pattern[i:end+1]
                    negated = len(char_class) > 1 and char_class[1] == "^"
                    components.append({
                        "position": i,
                        "token": char_class,
                        "meaning": f"character class ({'any of' if not negated else 'none of'})",
                    })
                    i = end + 1
                    continue
            elif c == "(":
                if i + 1 < len(pattern):
                    if pattern[i+1:i+3] == "?:":
                        components.append({"position": i, "token": "(?:...)", "meaning": "non-capturing group"})
                    elif pattern[i+1:i+3] == "?=":
                        components.append({"position": i, "token": "(?=...)", "meaning": "positive lookahead"})
                    elif pattern[i+1:i+3] == "?!":
                        components.append({"position": i, "token": "(?!...)", "meaning": "negative lookahead"})
                    elif pattern[i+1:i+3] == "?<":
                        components.append({"position": i, "token": "(?<name>...)", "meaning": "named capturing group"})
                    else:
                        components.append({"position": i, "token": "(...)", "meaning": "capturing group"})
            elif c == "|":
                components.append({"position": i, "token": "|", "meaning": "alternation (OR)"})

            i += 1

        # Count groups
        group_count = len(re.findall(r'\((?!\?)', pattern))

        return {
            "pattern": pattern,
            "length": len(pattern),
            "components": components,
            "group_count": group_count,
            "summary": f"Pattern with {len(components)} components and {group_count} capturing groups",
        }

    # ==================== Internal Helpers ====================

    @staticmethod
    def _check_text(text: str) -> None:
        if type(text) is not str or len(text) > MAX_TEXT:
            raise re.error("text too large")

    def _compile(self, pattern: str, flags: int) -> re.Pattern:
        """Compile and cache a regex pattern.

        Caller patterns are untrusted: an unbounded catastrophic
        pattern ((a+)+$) hangs the match forever, so the schema
        authority judgement gates compile, with the caller's
        IGNORECASE/VERBOSE flags folded in as inline prefixes
        (flags alone would hide (a|A)+ / verbose hazards).
        """
        if type(pattern) is not str or len(pattern) > MAX_PATTERN:
            raise re.error("pattern too large")
        if type(flags) is not int:
            raise re.error("flags must be an int")
        from src.common.schema_value import catastrophic_pattern

        probe = pattern
        if flags & re.IGNORECASE:
            probe = "(?i)" + probe
        if flags & re.VERBOSE:
            probe = "(?x)" + probe
        try:
            catastrophic = catastrophic_pattern(probe)
        except (RecursionError, ValueError):
            raise re.error("pattern too deeply nested")
        if catastrophic:
            raise re.error("catastrophic pattern rejected")
        cache_key = f"{pattern}:{flags}"

        if cache_key in self._pattern_cache:
            return self._pattern_cache[cache_key]

        try:
            compiled = re.compile(pattern, flags)
        except (RecursionError, ValueError) as e:
            # b30: "(" * 500 + "a" + ")" * 500 is inside the
            # pattern cap but crashes re.compile with
            # RecursionError; bad flag bits raise ValueError.
            # Both escaped every op's re.error handler.
            raise re.error(str(e) or "pattern rejected")

        # Simple cache with size limit
        cache_size = self._cache_size \
            if type(self._cache_size) is int \
            and 1 <= self._cache_size <= MAX_CACHE else 500
        if len(self._pattern_cache) >= cache_size:
            # Remove oldest entry
            oldest = next(iter(self._pattern_cache))
            del self._pattern_cache[oldest]

        self._pattern_cache[cache_key] = compiled
        return compiled

    @staticmethod
    def _match_budget(m: Match, slots: int, chars: int):
        groups = m.groups()
        group_dict = m.groupdict()
        slots += 1 + len(groups) + len(group_dict)
        chars += len(m.group(0)) \
            + sum(len(g or "") for g in groups) \
            + sum(len(v or "") for v in group_dict.values())
        if slots > MAX_ENTRIES or chars > MAX_RESULT:
            raise re.error("match result too large")
        return slots, chars

    def _match_to_info(self, m: Match) -> MatchInfo:
        """Convert a regex Match object to MatchInfo."""
        return MatchInfo(
            text=m.group(0),
            start=m.start(),
            end=m.end(),
            length=m.end() - m.start(),
            groups=list(m.groups()),
            group_dict=m.groupdict(),
        )

    # ==================== Statistics ====================

    def get_stats(self) -> Dict[str, Any]:
        """Get plugin statistics."""
        return {
            "common_patterns": len(self.COMMON_PATTERNS),
            "cache_size": len(self._pattern_cache),
            "cache_max": self._cache_size,
            "categories": list(set(p.category for p in self.COMMON_PATTERNS)),
        }
