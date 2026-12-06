"""Check the licence of search hits against their full info (:func:`with_licenses`).

YouTube's Creative Commons search filter (``search_youtube(creative_commons=True)``) is the
uploader's own declaration and is undocumented; Wikimedia Commons' guidance does not trust the
filter alone. :func:`with_licenses` is the check: it fetches each hit's full info (one request
per hit, so call it only on the hits a pipeline kept after screening, not on every search row)
and keeps those whose yt-dlp ``license`` field matches.

    >>> from yb.download import search_youtube, with_licenses  # doctest: +SKIP
    >>> hits = search_youtube("house dance footwork", limit=20, creative_commons=True)  # doctest: +SKIP
    >>> reusable = with_licenses(hits)  # doctest: +SKIP
    >>> [h.license for h in reusable]  # doctest: +SKIP
    ['Creative Commons Attribution license (reuse allowed)']

The check is the declared licence string, not legal advice: attribution and the other terms of the
licence still apply to what you reuse.

>>> from yb.download.youtube import SearchHit
>>> hit = SearchHit(id="a", title="t", duration=60, channel="c", url="https://youtu.be/a")
>>> with_licenses([hit], info_for=lambda url: {"license": "Creative Commons Attribution license (reuse allowed)"})[0].license
'Creative Commons Attribution license (reuse allowed)'
>>> with_licenses([hit], info_for=lambda url: {"license": None})
[]
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any, Literal

from yb.download.youtube import CookiesFile, SearchHit, youtube_video_info

logger = logging.getLogger(__name__)

#: What the default ``matching`` looks for in the ``license`` string (case-insensitive): the
#: Creative Commons licence YouTube offers is "Creative Commons Attribution license (reuse allowed)".
CREATIVE_COMMONS = "creative commons"

#: A ``matching`` is a substring (or several: any), or a function of the licence string.
LicenseMatch = str | Iterable[str] | Callable[[str], bool]


@dataclass(frozen=True)
class LicensedHit(SearchHit):
    """A :class:`~yb.download.youtube.SearchHit` with the ``license`` its full info declares."""

    license: str | None = None


def _matcher(matching: LicenseMatch) -> Callable[[str], bool]:
    if callable(matching):
        return matching
    needles = [matching] if isinstance(matching, str) else list(matching)
    if not needles or not all(isinstance(n, str) and n for n in needles):
        raise ValueError("matching must be a non-empty string, strings, or a function")
    lowered = [n.lower() for n in needles]
    return lambda license_: any(n in license_.lower() for n in lowered)


def with_licenses(
    hits: Iterable[SearchHit],
    *,
    matching: LicenseMatch = CREATIVE_COMMONS,
    on_error: Literal["skip", "raise"] = "skip",
    info_for: Callable[[str], dict[str, Any]] | None = None,
    extra_opts: dict | None = None,
    cookies_file: CookiesFile = None,
) -> list[LicensedHit]:
    """The ``hits`` whose full info declares a licence matching ``matching``, in order.

    One ``youtube_video_info`` request per hit. A hit with no ``license`` (YouTube's standard
    licence reads as none) never matches.

    Args:
        hits: Search hits (:func:`~yb.download.search_youtube`), or anything with a ``url``.
        matching: A substring of the licence string (case-insensitive; default
            ``"creative commons"``), several of them (any matches), or a function of the
            licence string returning whether to keep.
        on_error: What a failed fetch does: ``"skip"`` drops that hit (and logs a warning),
            ``"raise"`` lets the error out. An unverifiable hit is never kept.
        info_for: The fetch, ``url -> info dict`` (a seam: default :func:`youtube_video_info`
            with ``extra_opts`` and ``cookies_file``).
    """
    keep = _matcher(matching)
    if on_error not in ("skip", "raise"):
        raise ValueError(f"on_error must be 'skip' or 'raise', not {on_error!r}")
    fetch = info_for or (
        lambda url: youtube_video_info(
            url, extra_opts=extra_opts, cookies_file=cookies_file
        )
    )
    kept: list[LicensedHit] = []
    for hit in hits:
        try:
            license_ = fetch(hit.url).get("license")
        except Exception as exc:  # noqa: BLE001 - any fetch failure is "could not verify"
            if on_error == "raise":
                raise
            logger.warning(
                "with_licenses: dropped %s, its info could not be fetched: %s",
                hit.url,
                exc,
            )
            continue
        if isinstance(license_, str) and license_ and keep(license_):
            fields = {
                k: getattr(hit, k)
                for k in SearchHit.__dataclass_fields__
                if hasattr(hit, k)
            }
            kept.append(LicensedHit(**fields, license=license_))
    return kept
