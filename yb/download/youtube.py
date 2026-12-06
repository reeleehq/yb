"""Download YouTube videos (and their metadata) via yt-dlp.

The common case is one call — ``download_youtube_video(url)`` — which fetches
the best video+audio into ``~/Downloads`` as ``Title (video_id).mp4``. Every
knob (destination, format, filename template, and which sidecar metadata to
also save) is overridable, and any raw yt-dlp option can be passed through.

The destination defaults to ``$YB_DOWNLOAD_DIR`` when set, else ``~/Downloads``.
"""

from __future__ import annotations

import itertools
import math
import os
import shutil
import sys
import tempfile
import urllib.parse
import warnings
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from collections.abc import Callable
from functools import lru_cache
from typing import Any, Literal, Optional

from yb.download.ranges import (
    INFO_RANGE_KEY,
    TimeRange,
    Timestamp,
    range_opts,
    ranged_filename_template,
)
from yb.download.pacing import (
    BLOCK_PATTERNS,
    Pace,
    RateLimitedError,
    explain_rate_limit,
    pace_opts,
)
from yb.download.requirements import YT_DLP_INSTALL_HINT, with_runtime_opts
from yb.download.warn import PLUMBING_FILES, warn_at_caller

PathLike = str | Path

#: What :func:`download_youtube_audio` does when a format conversion fails.
OnConvertError = Literal["raise", "warn"]

_ON_CONVERT_ERROR_CHOICES = frozenset({"raise", "warn"})

#: What :func:`download_youtube_video` does when only the subtitles fail:
#: ``"warn"`` warns and downloads the video without them
#: (``result.subtitles_error`` says why), ``"raise"`` propagates the error. The
#: same vocabulary as :data:`OnConvertError`.
OnSubtitleError = Literal["raise", "warn"]

_ON_SUBTITLE_ERROR_CHOICES = frozenset({"raise", "warn"})

#: What a refused media download does (``download_youtube_video(on_media_refused=...)``).
OnMediaRefused = Literal["raise", "subtitles"]

_ON_MEDIA_REFUSED_CHOICES = frozenset({"raise", "subtitles"})

#: Phrases in yt-dlp's error when YouTube refuses the *media* after the metadata loaded: the
#: video data answered 403, or no format could be had. (yt-dlp words these
#: ``unable to download video data: HTTP Error 403: Forbidden`` and ``Requested format is not
#: available``; not pinned against a live 403, so a refusal worded otherwise still raises.)
MEDIA_REFUSED_MARKERS = ("HTTP Error 403", "Requested format is not available")

#: How yt-dlp's error starts when a subtitle fetch (not the video) failed.
SUBTITLE_FAILURE_MARKER = "Unable to download video subtitles"

#: yt-dlp options that ask for subtitle files.
_SUBTITLE_OPT_KEYS = ("writesubtitles", "writeautomaticsub")
#: yt-dlp params that print an item as ``process_info`` starts it (muted on a retry).
_FORCED_PRINT_FLAGS = tuple(
    f"force{f}"
    for f in ("title", "id", "url", "thumbnail", "description", "filename")
    + ("duration", "format", "json")
)
#: yt-dlp params mapping a ``when`` to templates to print (the ``"video"`` one is muted).
_PRINT_TEMPLATE_KEYS = ("forceprint", "print_to_file")

#: Env var that overrides the default download directory.
DOWNLOAD_DIR_ENV = "YB_DOWNLOAD_DIR"

#: Env var naming a Netscape-format cookies file to authenticate downloads with.
COOKIES_FILE_ENV = "YB_COOKIES_FILE"

#: Env var: when truthy (``1``/``true``/``yes``), each call hands yt-dlp a private
#: temporary copy of the cookies file instead of the file itself (see
#: :func:`_final_opts`). Set it for parallel workers sharing one file.
COOKIES_PRIVATE_COPY_ENV = "YB_COOKIES_PRIVATE_COPY"

#: Values of :data:`COOKIES_PRIVATE_COPY_ENV` that turn it on.
_TRUTHY = frozenset({"1", "true", "yes"})

#: Cookies file used when :data:`COOKIES_FILE_ENV` is unset and this file exists.
DEFAULT_COOKIES_FILE = "~/.config/yb/youtube-cookies.txt"

#: yt-dlp options that already say where cookies come from (so no default is added).
_COOKIE_OPT_KEYS = ("cookiefile", "cookiesfrombrowser")

#: What ``cookies_file`` accepts: a path, ``None`` (look for a default), or ``False`` (none).
CookiesFile = PathLike | Literal[False] | None

#: yt-dlp output template: human title plus the stable id, e.g. "My Talk (dQw4...).mp4".
DEFAULT_OUTTMPL = "%(title)s (%(id)s).%(ext)s"

#: Template for ``item_folders=True``: ``001_<id>/<id>.<ext>``, sidecars beside it.
ITEM_FOLDER_OUTTMPL = "%(playlist_index)03d_%(id)s/%(id)s.%(ext)s"

#: yt-dlp format selector for the best audio-only stream.
DEFAULT_AUDIO_FMT = "bestaudio/best"

#: Fields surfaced on the result's ``info`` (the rest of yt-dlp's dict is dropped).
_INFO_FIELDS = (
    "id",
    "title",
    "uploader",
    "channel",
    "channel_id",
    "duration",
    "upload_date",
    "view_count",
    "like_count",
    "description",
    "tags",
    "categories",
    "chapters",
    "webpage_url",
    "original_url",
    "thumbnail",
    "language",
    "license",
    "fps",
    "width",
    "height",
)


def _output_dir(download_dir: PathLike | None) -> Path:
    """``download_dir`` (default :func:`default_download_dir`), created."""
    out_dir = (
        Path(download_dir).expanduser() if download_dir else default_download_dir()
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def default_download_dir() -> Path:
    """Resolve the default download directory (``$YB_DOWNLOAD_DIR`` or ``~/Downloads``)."""
    override = os.environ.get(DOWNLOAD_DIR_ENV)
    if override:
        return Path(override).expanduser()
    return Path.home() / "Downloads"


@dataclass
class DownloadResult:
    """Outcome of a download.

    Attributes:
        path: The downloaded media file; ``None`` when the media was refused and only
            the subtitles were fetched (``on_media_refused="subtitles"``).
        info: A trimmed metadata dict (see :data:`_INFO_FIELDS`).
        sidecars: Map of extra artifacts written (``info_json``, ``thumbnail``,
            ``description``, ``subtitles`` → path(s)).
        subtitles_error: Why some or all of the requested subtitles are missing,
            when the video was downloaded without them
            (``on_subtitle_error="warn"``); fetch them later with
            :func:`download_youtube_subtitles`.
        media_error: Why there is no media (yt-dlp's message), when ``path`` is ``None``.
    """

    path: Path | None
    info: dict[str, Any]
    sidecars: dict[str, Any] = field(default_factory=dict)
    subtitles_error: str | None = None
    media_error: str | None = None

    @property
    def video_id(self) -> str:
        """The YouTube video id."""
        return self.info.get("id", "")


def default_cookies_file() -> Path | None:
    """The cookies file downloads use when none is passed, or ``None``.

    ``$YB_COOKIES_FILE`` if set, else ``~/.config/yb/youtube-cookies.txt`` if it
    exists. A file named by the env var that does not exist is skipped with a
    warning (a typo should not silently fall back to anonymous downloads).
    """
    named = os.environ.get(COOKIES_FILE_ENV)
    if named:
        path = Path(named).expanduser()
        if path.is_file():
            return path
        warn_at_caller(
            f"${COOKIES_FILE_ENV} points to a file that does not exist; "
            "downloading without cookies."
        )
        return None
    path = Path(DEFAULT_COOKIES_FILE).expanduser()
    return path if path.is_file() else None


#: Fields on a cookie line of a Netscape cookies file (tab-separated).
_COOKIE_FIELDS = 7


def _malformed_cookie_lines(path: Path) -> list[int]:
    """1-based numbers of the lines yt-dlp would reject (never their content).

    yt-dlp prints a rejected line verbatim to stderr, cookie value included and
    whatever ``quiet`` says, so yb checks the file first and reports line numbers.
    """
    bad = []
    for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        stripped = line.strip()
        if not stripped or (
            stripped.startswith("#") and not stripped.startswith("#HttpOnly_")
        ):
            continue
        if len(line.split("\t")) != _COOKIE_FIELDS:
            bad.append(n)
    return bad


def _usable_cookies_file(path: Path, *, explicit: bool) -> str | None:
    """``str(path)`` if it is a well-formed cookies file, else raise / warn+``None``."""
    bad = _malformed_cookie_lines(path)
    if not bad:
        return str(path)
    msg = (
        f"cookies file {path} is not in Netscape format "
        f"(malformed line(s): {bad[:5]}); fields must be tab-separated."
    )
    if explicit:
        raise ValueError(msg)
    warn_at_caller(msg + " Downloading without cookies.")
    return None


def _cookie_opts(
    cookies_file: CookiesFile,
    *,
    cookies_from_browser: str | tuple | None = None,
    extra_opts: dict | None = None,
) -> dict[str, Any]:
    """yt-dlp cookie options for ``cookies_file`` (merge these *before* ``extra_opts``).

    An explicit ``cookies_file`` is used as given (``FileNotFoundError`` if it is
    missing). The default file (:func:`default_cookies_file`) is used only when
    nothing else says where cookies come from: no ``cookies_from_browser`` and no
    ``cookiefile`` / ``cookiesfrombrowser`` in ``extra_opts``. ``False`` opts out.
    """
    if cookies_file is False:
        return {}
    if cookies_file is not None:
        path = Path(cookies_file).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"cookies_file not found: {path}")
        if cookies_from_browser or "cookiesfrombrowser" in (extra_opts or {}):
            # yt-dlp would merge the browser's whole jar into this file on exit.
            raise ValueError(
                "cookies_file cannot be combined with a browser cookie source: "
                "yt-dlp would write the browser's cookies into the file."
            )
        return {"cookiefile": _usable_cookies_file(path, explicit=True)}
    if cookies_from_browser or any(k in (extra_opts or {}) for k in _COOKIE_OPT_KEYS):
        return {}
    path = default_cookies_file()
    usable = _usable_cookies_file(path, explicit=False) if path else None
    return {"cookiefile": usable} if usable else {}


def _wants_private_cookie_copy(path: str, *, private_copy: bool | None = None) -> bool:
    """Whether yt-dlp must not get ``path`` itself: asked to, unwritable, or the env asks."""
    if private_copy is not None:
        return private_copy
    env = os.environ.get(COOKIES_PRIVATE_COPY_ENV, "").strip().lower()
    return env in _TRUTHY or not os.access(path, os.W_OK)


@contextmanager
def _final_opts(
    opts: dict[str, Any],
    cookie_opts: dict[str, Any],
    extra_opts: dict | None,
    *,
    private_copy: bool | None = None,
):
    """Yield the merged yt-dlp options (``opts``, cookies, then ``extra_opts``).

    yt-dlp rewrites its ``cookiefile`` on exit, so a file that is readable but
    not writable (a read-only secret mount) makes it raise ``PermissionError``
    after a successful download, and parallel workers sharing one file can leave
    it half-written. Whatever the cookie file's source (``cookies_file``, the
    default, or ``extra_opts``), in those cases (or when
    :data:`COOKIES_PRIVATE_COPY_ENV` is set) yt-dlp gets a 0600 temporary copy,
    deleted on exit; the cookies it refreshes are then not persisted back.
    ``private_copy`` overrides that rule (``True``: always copy, so the file is
    never written; ``False``: never copy).
    """
    merged = {**opts, **cookie_opts, **(extra_opts or {})}
    source = merged.get("cookiefile")
    # A missing path is left for yt-dlp to report.
    if not (
        source
        and Path(source).is_file()
        and _wants_private_cookie_copy(source, private_copy=private_copy)
    ):
        yield merged
        return
    fd, copy = tempfile.mkstemp(prefix="yb-cookies-", suffix=".txt")  # mode 0600
    try:
        with os.fdopen(fd, "wb") as out, open(source, "rb") as src:
            shutil.copyfileobj(src, out)
        yield {**merged, "cookiefile": copy}
    finally:
        Path(copy).unlink(missing_ok=True)


def youtube_dl_cls():
    """``yt_dlp.YoutubeDL``, or an ``ImportError`` that says how to install it."""
    try:
        from yt_dlp import YoutubeDL
    except ImportError as exc:
        raise ImportError(YT_DLP_INSTALL_HINT) from exc
    return YoutubeDL


@contextmanager
def youtube_dl(
    base_opts: dict[str, Any],
    *,
    extra_opts: dict | None = None,
    cookies_file: CookiesFile = None,
    cookies_from_browser: str | tuple | None = None,
    ydl_cls: Callable[[dict], Any] | None = None,
    private_cookie_copy: bool | None = None,
):
    """Yield a ``YoutubeDL`` built the way every yb download builds one.

    Options merge as ``base_opts``, then cookies (see :func:`_cookie_opts`), then
    ``extra_opts``, then the JS-runtime options; a cookie file yt-dlp must not
    rewrite is handed over as a private copy (see :func:`_final_opts`).

    Args:
        base_opts: The caller's yt-dlp options.
        extra_opts: Raw yt-dlp options merged after everything but the runtime.
        cookies_file: As in :func:`download_youtube_video`.
        cookies_from_browser: A browser cookie source the caller already put in
            ``base_opts`` (suppresses the default cookies file).
        ydl_cls: What to build instead of ``yt_dlp.YoutubeDL`` (a subclass, a
            fake in tests); default :func:`youtube_dl_cls`.
        private_cookie_copy: ``True`` hands yt-dlp a copy of the cookies file
            so it is never rewritten (a read-only check); ``None`` applies the
            usual rule (see :func:`_final_opts`).

    Raises:
        ImportError: yt-dlp is not installed (with the install command).
    """
    cls = ydl_cls or youtube_dl_cls()
    cookie_opts = _cookie_opts(
        cookies_file, cookies_from_browser=cookies_from_browser, extra_opts=extra_opts
    )
    with _final_opts(
        base_opts, cookie_opts, extra_opts, private_copy=private_cookie_copy
    ) as opts:
        with cls(with_runtime_opts(opts)) as ydl:
            yield ydl


def _extract_info(
    target: str,
    base_opts: dict[str, Any],
    *,
    extra_opts: dict | None,
    cookies_file: CookiesFile,
) -> dict | None:
    """Metadata-only yt-dlp extraction through :func:`youtube_dl`."""
    with youtube_dl(base_opts, extra_opts=extra_opts, cookies_file=cookies_file) as ydl:
        return ydl.extract_info(target, download=False)


def youtube_video_info(
    url: str,
    *,
    extra_opts: dict | None = None,
    cookies_file: CookiesFile = None,
) -> dict[str, Any]:
    """Fetch a video's metadata without downloading it.

    Returns the trimmed info dict (see :data:`_INFO_FIELDS`). Useful to preview
    the title/duration/chapters before deciding to download.

    ``cookies_file``: see :func:`download_youtube_video`.
    """
    info = _extract_info(
        url,
        {"quiet": True, "skip_download": True, "noplaylist": True},
        extra_opts=extra_opts,
        cookies_file=cookies_file,
    )
    return trim_info(info)


def download_youtube_video(
    url: str,
    *,
    download_dir: PathLike | None = None,
    fmt: str = "bestvideo+bestaudio/best",
    merge_to: str | None = "mp4",
    filename_template: str = DEFAULT_OUTTMPL,
    write_info_json: bool = False,
    write_thumbnail: bool = False,
    write_description: bool = False,
    write_subtitles: bool = False,
    write_auto_subtitles: bool = False,
    subtitle_langs: tuple[str, ...] = ("en",),
    quiet: bool = True,
    extra_opts: dict | None = None,
    start: Timestamp | None = None,
    end: Timestamp | None = None,
    precise_cuts: bool = False,
    cookies_file: CookiesFile = None,
    pace: Pace | str | None = None,
    on_subtitle_error: OnSubtitleError = "warn",
    on_media_refused: OnMediaRefused = "raise",
) -> DownloadResult:
    """Download a YouTube video to ``download_dir`` (default ``~/Downloads``).

    Simplest use: ``download_youtube_video(url)`` → best quality merged to mp4,
    named ``Title (video_id).mp4`` in ``~/Downloads``.

    Args:
        url: The video URL (or id).
        download_dir: Destination directory. Defaults to
            :func:`default_download_dir`.
        fmt: yt-dlp format selector (default best video + best audio).
        merge_to: Container to merge video+audio into (default ``"mp4"``;
            requires ffmpeg). Set ``None`` to keep yt-dlp's default.
        filename_template: yt-dlp output template (default
            ``"%(title)s (%(id)s).%(ext)s"``).
        write_info_json: Also save the full metadata as ``*.info.json``.
        write_thumbnail: Also save the thumbnail image.
        write_description: Also save the description as ``*.description``.
        write_subtitles: Also save uploaded subtitles for ``subtitle_langs``.
        write_auto_subtitles: Also save auto-generated subtitles.
        subtitle_langs: Subtitle languages to fetch when subtitles are enabled.
        quiet: Suppress yt-dlp console output.
        extra_opts: Any additional raw yt-dlp options (merged last, so they win).
        start, end: Download only this span: seconds (``7.9``) or a timestamp
            (``"0:07.9"``, ``"1:02:03"``). Either may be given alone (``end``
            only = from the beginning; ``start`` only = to the end). The span
            is recorded in ``info["download_range"]`` as ``{"start", "end"}``
            seconds (``end`` is ``None`` for "to the end"), and, with the
            default ``filename_template``, in the filename (``Title (id)
            [7.9-8.75].mp4``) so a clip never collides with the full video.
            Needs ffmpeg (see :mod:`yb.download.ranges`).
        precise_cuts: With ``start``/``end``, re-encode at the cuts for
            frame-accurate bounds (slower) instead of cutting at keyframes.
        cookies_file: Netscape-format cookies file to authenticate with (for
            headless servers where ``cookies_from_browser`` cannot work). Default
            ``None`` reads ``$YB_COOKIES_FILE``, else
            ``~/.config/yb/youtube-cookies.txt`` if it exists, else sends no
            cookies. An explicit ``cookies_from_browser`` or ``extra_opts``
            cookie option suppresses that default; ``False`` opts out of it.
            The file is checked first (``ValueError`` if explicit, else a
            warning, naming only line numbers). It cannot be combined with a
            browser cookie source. yt-dlp rewrites the file with refreshed
            cookies on exit, so a file that is not writable is handed over as a
            private temporary copy instead, as is every file when
            ``$YB_COOKIES_PRIVATE_COPY`` is truthy (use it for parallel workers
            sharing one file); refreshed cookies are then not persisted.
        pace: Be gentle with YouTube: a :class:`~yb.download.pacing.Pace` or a
            preset name (``"polite"``: sleep 20-60 s between items, 1 s between
            requests, 4 MB/s cap). Default ``None`` adds nothing. Raw yt-dlp
            options in ``extra_opts`` win over it.
        on_subtitle_error: When subtitles were asked for and only their fetch
            fails (YouTube rate-limits its captions endpoint before the video
            one): ``"warn"`` (default) warns, processes the video again without
            subtitles (even if ``extra_opts`` asks for them; the formats chosen
            are kept, nothing is extracted twice), and records the reason in
            ``result.subtitles_error``; ``"raise"`` propagates the error (a
            :class:`~yb.download.RateLimitedError` for a 429, saying only the
            subtitles were refused). See :func:`install_subtitle_fallback`.
        on_media_refused: When the metadata loads but YouTube refuses the media (a 403
            on the video data, or "Requested format is not available", see
            :data:`MEDIA_REFUSED_MARKERS`): ``"raise"`` (default) propagates the
            error; ``"subtitles"`` fetches the subtitles for ``subtitle_langs``
            (as :func:`download_youtube_subtitles`, auto-generated ones too) and
            returns a result whose ``path`` is ``None`` and whose ``media_error``
            says why, so a caller that only needs the text still gets it. A block
            (429 or a bot wall) is never a refusal: it raises
            :class:`~yb.download.RateLimitedError` either way.

    Returns:
        A :class:`DownloadResult` with the media path (``None`` after a refusal with
        ``on_media_refused="subtitles"``), trimmed ``info``, and any ``sidecars`` written.

    Raises:
        ValueError: If ``start``/``end`` is not a timestamp, ``end`` is not
            after ``start``, or ``on_subtitle_error`` is unknown. Raised before
            anything is fetched or written.
        RateLimitedError: On HTTP 429 or a "confirm you're not a bot" wall.
    """
    time_range = TimeRange.of(start=start, end=end)
    if time_range is None and precise_cuts:
        raise ValueError("precise_cuts needs a start and/or end to cut at")
    _check_choice("on_subtitle_error", on_subtitle_error, _ON_SUBTITLE_ERROR_CHOICES)
    _check_choice("on_media_refused", on_media_refused, _ON_MEDIA_REFUSED_CHOICES)

    out_dir = _output_dir(download_dir)

    opts: dict[str, Any] = {
        "format": fmt,
        "outtmpl": str(out_dir / filename_template),
        "noplaylist": True,
        "quiet": quiet,
        "writeinfojson": write_info_json,
        "writethumbnail": write_thumbnail,
        "writedescription": write_description,
        "writesubtitles": write_subtitles,
        "writeautomaticsub": write_auto_subtitles,
        "subtitleslangs": list(subtitle_langs),
    }
    if merge_to:
        opts["merge_output_format"] = merge_to
    if time_range:
        opts.update(range_opts(time_range, precise_cuts=precise_cuts))
        if filename_template == DEFAULT_OUTTMPL:
            opts["outtmpl"] = str(
                out_dir
                / ranged_filename_template(
                    filename_template, time_range, precise_cuts=precise_cuts
                )
            )
    opts.update(pace_opts(pace))

    refused: str | None = None
    with (
        explain_rate_limit(),
        youtube_dl(opts, extra_opts=extra_opts, cookies_file=cookies_file) as ydl,
    ):
        failures = install_subtitle_fallback(ydl, on_subtitle_error=on_subtitle_error)
        try:
            info = ydl.extract_info(url, download=True)
        except Exception as exc:
            refused = _media_refusal(exc)
            if on_media_refused != "subtitles" or refused is None:
                raise
    if refused is not None:
        return _subtitles_only_result(
            url,
            refused,
            download_dir=out_dir,
            subtitle_langs=subtitle_langs,
            filename_template=filename_template,
            quiet=quiet,
            extra_opts=extra_opts,
            cookies_file=cookies_file,
            pace=pace,
        )
    subtitles_error = failures[0].error if failures else None
    path = resolve_output_path(info, ydl, out_dir, merge_to)
    sidecars = _collect_sidecars(
        info,
        path,
        info_json=write_info_json,
        thumbnail=write_thumbnail,
        description=write_description,
        subtitles=write_subtitles or write_auto_subtitles,
    )
    trimmed = trim_info(info)
    if time_range and "download_ranges" not in (extra_opts or {}):
        trimmed[INFO_RANGE_KEY] = time_range.as_info()
    return DownloadResult(
        path=path, info=trimmed, sidecars=sidecars, subtitles_error=subtitles_error
    )


def _media_refusal(exc: BaseException) -> str | None:
    """yt-dlp's message when ``exc`` is the media being refused (not a block), else ``None``."""
    if isinstance(exc, RateLimitedError) or BLOCK_PATTERNS.search(str(exc)):
        return None
    message = str(exc)
    return message.strip() if any(m in message for m in MEDIA_REFUSED_MARKERS) else None


def _subtitles_only_result(
    url: str,
    media_error: str,
    *,
    download_dir: Path,
    subtitle_langs: tuple[str, ...],
    filename_template: str,
    quiet: bool,
    extra_opts: dict | None,
    cookies_file: CookiesFile,
    pace: Pace | str | None,
) -> DownloadResult:
    """The result of a refused media download: the subtitles, no ``path``, and why."""
    files = download_youtube_subtitles(
        url,
        download_dir=download_dir,
        subtitle_langs=subtitle_langs,
        filename_template=filename_template,
        quiet=quiet,
        extra_opts=extra_opts,
        cookies_file=cookies_file,
        pace=pace,
    )
    info = youtube_video_info(url, extra_opts=extra_opts, cookies_file=cookies_file)
    return DownloadResult(
        path=None,
        info=info,
        sidecars={"subtitles": files} if files else {},
        media_error=media_error,
    )


def _subtitle_failure(exc: BaseException) -> str | None:
    """yt-dlp's message when ``exc`` is a failed subtitle fetch, else ``None``."""
    message = str(exc)
    start = message.find(SUBTITLE_FAILURE_MARKER)
    return message[start:].strip() if start >= 0 else None


def _check_choice(name: str, value: str, choices: frozenset[str]) -> None:
    if value not in choices:
        raise ValueError(f"{name} must be one of {sorted(choices)}, got {value!r}")


def download_youtube_subtitles(
    url: str,
    *,
    download_dir: PathLike | None = None,
    subtitle_langs: tuple[str, ...] = ("en",),
    auto_subtitles: bool = True,
    filename_template: str = DEFAULT_OUTTMPL,
    quiet: bool = True,
    extra_opts: dict | None = None,
    cookies_file: CookiesFile = None,
    pace: Pace | str | None = None,
) -> list[Path]:
    """Download only a video's subtitles (no media); returns the files written.

    The companion of ``on_subtitle_error="warn"``: when a video came down
    without its subtitles (``result.subtitles_error``), fetch them later into
    the same folder, named like the video so they sit beside it:

        >>> r = download_youtube_video(url, write_subtitles=True)  # doctest: +SKIP
        >>> if r.subtitles_error:  # doctest: +SKIP
        ...     download_youtube_subtitles(url, download_dir=r.path.parent)

    Args:
        url: The video URL (or id).
        download_dir: Destination directory (default :func:`default_download_dir`).
        subtitle_langs: Languages to fetch.
        auto_subtitles: Also fetch auto-generated subtitles (default ``True``).
        filename_template: As in :func:`download_youtube_video` (the subtitle
            extension is added to it).
        quiet: Suppress yt-dlp console output.
        extra_opts: Additional raw yt-dlp options (merged last).
        cookies_file: See :func:`download_youtube_video`.
        pace: As in :func:`download_youtube_video`; ``"polite"`` is the usual
            choice right after the captions endpoint answered 429.

    Returns:
        The subtitle files beside the video's name (any language, ``.vtt`` or
        ``.srt``), including ones an earlier run left there.

    Raises:
        RateLimitedError: On HTTP 429 or a "confirm you're not a bot" wall.
    """
    out_dir = _output_dir(download_dir)
    opts = {
        "quiet": quiet,
        "skip_download": True,
        "noplaylist": True,
        "writesubtitles": True,
        "writeautomaticsub": auto_subtitles,
        "subtitleslangs": list(subtitle_langs),
        "outtmpl": str(out_dir / filename_template),
        **pace_opts(pace),
    }
    with (
        explain_rate_limit(),
        youtube_dl(opts, extra_opts=extra_opts, cookies_file=cookies_file) as ydl,
    ):
        info = ydl.extract_info(url, download=True)
    # Not requested_subtitles' `filepath`: that is the temp name under `paths`.
    named_like = Path(ydl.prepare_filename(info or {}))
    found = _collect_sidecars(
        info,
        named_like,
        info_json=False,
        thumbnail=False,
        description=False,
        subtitles=True,
    )
    return found.get("subtitles", [])


def download_youtube_audio(
    url: str,
    *,
    download_dir: PathLike | None = None,
    audio_format: str | None = None,
    bitrate: str | None = None,
    keep_original: bool = False,
    on_error: OnConvertError = "raise",
    fmt: str = DEFAULT_AUDIO_FMT,
    filename_template: str = DEFAULT_OUTTMPL,
    write_info_json: bool = False,
    write_thumbnail: bool = False,
    write_description: bool = False,
    write_subtitles: bool = False,
    write_auto_subtitles: bool = False,
    subtitle_langs: tuple[str, ...] = ("en",),
    quiet: bool = True,
    extra_opts: dict | None = None,
    start: Timestamp | None = None,
    end: Timestamp | None = None,
    precise_cuts: bool = False,
    cookies_file: CookiesFile = None,
    pace: Pace | str | None = None,
    on_subtitle_error: OnSubtitleError = "warn",
) -> DownloadResult:
    """Download only a video's audio (no video stream).

    Simplest use: ``download_youtube_audio(url)`` → the best audio stream, kept
    in whatever format the source offers (YouTube's is usually Opus in a
    ``.webm`` container), named ``Title (video_id).webm`` in ``~/Downloads``.

    Pass ``audio_format`` to get a specific format instead:

        >>> download_youtube_audio(url, audio_format="mp3")  # doctest: +SKIP

    Args:
        url: The video URL (or id).
        download_dir: Destination directory. Defaults to
            :func:`default_download_dir`.
        audio_format: Target format as an extension (``"mp3"``, ``".wav"``, ...).
            The default ``None`` means **no conversion** — keep the downloaded
            bytes exactly as they came, which needs no ffmpeg and avoids
            re-encoding a lossy stream into another lossy format.
        bitrate: Bitrate for lossy targets (e.g. ``"320k"``). Ignored when
            ``audio_format`` is lossless or ``None``.
        keep_original: When converting, also keep the originally downloaded
            file (by default it is removed once converted).
        on_error: What to do when conversion fails (ffmpeg missing or erroring).
            ``"raise"`` (default) propagates
            :class:`~yb.audio_convert.AudioConversionError`; ``"warn"`` emits a
            warning and returns the unconverted download. Either way the
            downloaded audio is left on disk — a failed conversion never costs
            you the download.
        fmt: yt-dlp format selector (default best audio-only stream).
        filename_template: yt-dlp output template (default
            ``"%(title)s (%(id)s).%(ext)s"``).
        write_info_json: Also save the full metadata as ``*.info.json``.
        write_thumbnail: Also save the thumbnail image.
        write_description: Also save the description as ``*.description``.
        write_subtitles: Also save uploaded subtitles for ``subtitle_langs``.
        write_auto_subtitles: Also save auto-generated subtitles.
        subtitle_langs: Subtitle languages to fetch when subtitles are enabled.
        quiet: Suppress yt-dlp console output.
        extra_opts: Any additional raw yt-dlp options (merged last, so they win).
        pace, on_subtitle_error: As in :func:`download_youtube_video`.
        start, end, precise_cuts: Download only a span, as in
            :func:`download_youtube_video`:

                >>> download_youtube_audio(url, start="0:07.9", end="0:08.75")  # doctest: +SKIP

    Returns:
        A :class:`DownloadResult` whose ``path`` is the audio file — converted
        when ``audio_format`` was given and conversion succeeded.

    Raises:
        ValueError: If ``on_error`` is not ``"raise"`` or ``"warn"``.
        AudioConversionError: If conversion fails and ``on_error="raise"``.
    """
    _check_choice("on_error", on_error, _ON_CONVERT_ERROR_CHOICES)

    result = download_youtube_video(
        url,
        download_dir=download_dir,
        fmt=fmt,
        merge_to=None,  # keep the audio stream's own container
        filename_template=filename_template,
        write_info_json=write_info_json,
        write_thumbnail=write_thumbnail,
        write_description=write_description,
        write_subtitles=write_subtitles,
        write_auto_subtitles=write_auto_subtitles,
        subtitle_langs=subtitle_langs,
        quiet=quiet,
        extra_opts=extra_opts,
        start=start,
        end=end,
        precise_cuts=precise_cuts,
        cookies_file=cookies_file,
        pace=pace,
        on_subtitle_error=on_subtitle_error,
    )
    if audio_format is None:
        return result

    from yb.audio_convert import AudioConversionError, convert_audio

    original = result.path
    try:
        converted = convert_audio(original, audio_format, bitrate=bitrate)
    except AudioConversionError:
        if on_error == "raise":
            raise
        warnings.warn(
            f"Could not convert to {audio_format!r}; keeping the downloaded "
            f"file as is: {original}",
            stacklevel=2,
        )
        return result

    if converted != original and not keep_original:
        original.unlink(missing_ok=True)
    result.path = converted
    return result


@dataclass(frozen=True)
class SearchHit:
    """One row of :func:`search_youtube` (flat extraction: no per-video fetch).

    ``duration`` is in seconds and may be ``None`` (live streams, some results),
    as may ``view_count``.

    ``upload_date`` is an ISO date (``"2026-11-13"``) when yt-dlp's flat listing
    carries ``upload_date`` or a ``timestamp``/``release_timestamp``, else ``None``.
    YouTube's results page usually shows only "3 weeks ago", which yt-dlp does
    not turn into a date, so expect ``None`` often; ``youtube_video_info`` has
    the exact date.
    """

    id: str
    title: str
    duration: float | None
    channel: str | None
    url: str
    view_count: int | None = None
    upload_date: str | None = None


#: Cap on ``limit`` so a typo does not turn into a thousand-result query.
MAX_SEARCH_LIMIT = 50

#: YouTube's search results page; yt-dlp extracts it as a playlist of hits.
SEARCH_RESULTS_URL = "https://www.youtube.com/results"

#: YouTube's ``sp`` search parameter restricting hits to the Creative Commons
#: licence (the decoded value; YouTube's own links show it encoded twice).
#: Undocumented; verified empirically (every hit's full info carried
#: ``license = "Creative Commons Attribution license (reuse allowed)"``).
CREATIVE_COMMONS_SP = "EgIwAQ=="

#: YouTube's ``sp`` search parameter for videos only: the one yt-dlp's ``ytsearchN:``
#: sends (``extractor/youtube/_search.py``), so the default search is that search.
VIDEOS_SP = "EgIQAfABAQ=="

#: yt-dlp's ``ie_key`` of a video row (channel and playlist rows have others).
_VIDEO_IE_KEY = "Youtube"


def search_youtube(
    query: str,
    *,
    limit: int = 5,
    sp: str | None = None,
    creative_commons: bool = False,
    min_s: float | None = None,
    max_s: float | None = None,
    max_age_days: float | None = None,
    keep: Callable[[SearchHit], bool] | None = None,
    scan: int = MAX_SEARCH_LIMIT,
    extra_opts: dict | None = None,
    cookies_file: CookiesFile = None,
) -> list[SearchHit]:
    """Search YouTube by name; returns up to ``limit`` hits, best match first.

    Hand a hit's ``url`` to :func:`download_youtube_audio` /
    :func:`download_youtube_video`:

        >>> hits = search_youtube("हनुमान चालीसा हरिहरन", limit=6)  # doctest: +SKIP
        >>> download_youtube_audio(hits[0].url)  # doctest: +SKIP

    Candidates for a pipeline to screen before fetching anything, e.g. reusable
    clips of a useful length:

        >>> search_youtube("house dance footwork", limit=20, creative_commons=True,
        ...                min_s=45, max_s=900)  # doctest: +SKIP

    Uses flat extraction of YouTube's search results page (no per-video fetch),
    sharing the cookie and JS-runtime handling of the downloads. Only video rows
    are returned (YouTube's channel rows are dropped); a Short's ``url`` is its
    ``/shorts/`` link. Rows are read until ``limit`` hits pass (``min_s``,
    ``max_s``, ``max_age_days``, ``keep``), up to ``scan`` rows.

    Args:
        query: What to search for (any script).
        limit: How many hits to return at most, 1..:data:`MAX_SEARCH_LIMIT`.
        sp: YouTube's own search filter, the results page's ``sp`` parameter (upload
            date, duration buckets, features, ... as YouTube's filter menu encodes
            them in its links; the links' percent-encoded form is decoded here).
            Default :data:`VIDEOS_SP`, videos only: the search yt-dlp's
            ``ytsearchN:`` makes. ``""``: no filter (channel and playlist rows are
            still dropped).
        creative_commons: Shorthand for ``sp=CREATIVE_COMMONS_SP``: only videos
            their uploader licensed as Creative Commons. The filter is YouTube's
            declaration; check a hit's full info (``license``) before relying on it.
        min_s, max_s: Keep only hits whose duration is within these bounds
            (non-negative seconds, inclusive); a hit with no reported duration is
            dropped when either bound is set.
        max_age_days: Keep only hits uploaded at most this many days ago (inclusive,
            by :attr:`SearchHit.upload_date`, UTC). A hit with no date is dropped
            (as with ``min_s`` and a hit with no duration), and the flat listing
            often carries none: expect few or no hits, then screen with
            ``youtube_video_info`` or YouTube's own date filter through ``sp``.
        keep: Keep only hits for which this returns true (after the bounds).
        scan: How many result rows to read at most, ``limit``..
            :data:`MAX_SEARCH_LIMIT`. Rows are read lazily: result pages (about 20
            rows each) are fetched only until ``limit`` hits pass, so with no
            filter that is about ``limit`` rows.
        extra_opts: Additional raw yt-dlp options (merged last).
        cookies_file: See :func:`download_youtube_video`.

    Raises:
        ValueError: If ``query`` is blank, ``limit`` or ``scan`` is out of range,
            ``min_s`` is above ``max_s``, ``max_age_days`` is negative or not a
            number, or ``sp`` and ``creative_commons`` are
            both given.
    """
    if not query.strip():
        raise ValueError("query must not be blank")
    for name, count in (("limit", limit), ("scan", scan)):
        if not isinstance(count, int) or isinstance(count, bool):
            raise TypeError(f"{name} must be an int, got {count!r}")
    if not 1 <= limit <= MAX_SEARCH_LIMIT:
        raise ValueError(f"limit must be in 1..{MAX_SEARCH_LIMIT}, got {limit}")
    for name, bound in (("min_s", min_s), ("max_s", max_s)):
        if bound is not None and not _is_seconds(bound):
            raise ValueError(f"{name} must be a non-negative number, got {bound!r}")
    if min_s is not None and max_s is not None and min_s > max_s:
        raise ValueError(f"min_s ({min_s}) is above max_s ({max_s})")
    if max_age_days is not None and not _is_seconds(max_age_days):
        raise ValueError(
            f"max_age_days must be a non-negative number, got {max_age_days!r}"
        )
    if sp is not None and creative_commons:
        raise ValueError("pass sp or creative_commons=True, not both")
    if not limit <= scan <= MAX_SEARCH_LIMIT:
        raise ValueError(f"scan must be in {limit}..{MAX_SEARCH_LIMIT}, got {scan}")

    if creative_commons:
        sp = CREATIVE_COMMONS_SP
    elif sp is None:
        sp = VIDEOS_SP
    while "%" in sp:  # a filter-menu link's sp is percent-encoded (twice)
        sp = urllib.parse.unquote(sp)
    opts: dict[str, Any] = {"quiet": True, "skip_download": True, "extract_flat": True}
    target = _search_results_url(query, sp=sp)
    with youtube_dl(opts, extra_opts=extra_opts, cookies_file=cookies_file) as ydl:
        # unprocessed: the entries stay a lazy generator, so pages are fetched only
        # as rows are read (a processed playlist resolves every row up front)
        info = ydl.extract_info(target, download=False, process=False)
        entries = itertools.islice((info or {}).get("entries") or (), scan)
        hits = (_search_hit(e) for e in entries if _is_video_entry(e))
        recent = _not_older_than(max_age_days)
        passing = (
            h
            for h in hits
            if _within(h.duration, min_s, max_s)
            and recent(h.upload_date)
            and (keep is None or keep(h))
        )
        return list(itertools.islice(passing, limit))


def _is_video_entry(entry: dict | None) -> bool:
    """A search row for a video: not empty, and not a channel or playlist row.

    YouTube mixes channel rows into results (``ie_key`` ``"YoutubeTab"``); a
    caller downloading ``hits[0].url`` must not get a whole channel.
    """
    if not entry or not (entry.get("id") or entry.get("url")):
        return False
    return entry.get("ie_key") in (None, _VIDEO_IE_KEY)


def _is_seconds(value: Any) -> bool:
    """A finite, non-negative real number (``bool`` is not one)."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _search_results_url(query: str, *, sp: str) -> str:
    """The results page for ``query`` with YouTube's ``sp`` filter applied."""
    params = {"search_query": query, **({"sp": sp} if sp else {})}
    return f"{SEARCH_RESULTS_URL}?{urllib.parse.urlencode(params)}"


def _within(duration: float | None, min_s: float | None, max_s: float | None) -> bool:
    """Whether ``duration`` is within the bounds; unknown passes only with no bound."""
    if min_s is None and max_s is None:
        return True
    if duration is None:
        return False
    return (min_s is None or duration >= min_s) and (max_s is None or duration <= max_s)


def _not_older_than(max_age_days: float | None) -> Callable[[str | None], bool]:
    """A test on an ISO upload date: not older than ``max_age_days``; unknown fails when set."""
    if max_age_days is None:
        return lambda date: True
    from datetime import datetime, timedelta, timezone

    cutoff = (
        (datetime.now(timezone.utc) - timedelta(days=max_age_days)).date().isoformat()
    )
    return lambda date: date is not None and date >= cutoff


def _entry_url(entry: dict) -> str | None:
    """The URL a yt-dlp flat entry carries itself (shared by search and playlist rows)."""
    return entry.get("url") or entry.get("webpage_url") or None


def _iso_date(entry: dict) -> str | None:
    """An ISO ``YYYY-MM-DD`` from a flat entry's ``upload_date`` / timestamps, else ``None``."""
    raw = str(entry.get("upload_date") or "")
    if len(raw) == 8 and raw.isdigit():
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:]}"
    ts = entry.get("timestamp") or entry.get("release_timestamp")
    if isinstance(ts, (int, float)):
        from datetime import datetime, timezone

        return datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()
    return None


def _search_hit(entry: dict) -> SearchHit:
    video_id = entry.get("id") or ""
    watch_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else ""
    return SearchHit(
        id=video_id,
        title=entry.get("title") or "",
        duration=entry.get("duration"),
        channel=entry.get("channel") or entry.get("uploader"),
        url=_entry_url(entry) or watch_url,
        view_count=entry.get("view_count"),
        upload_date=_iso_date(entry),
    )


def _flat_playlist_entry(entry: dict) -> dict[str, Any]:
    """A :func:`youtube_playlist_info` row (``webpage_url`` key) from a flat entry.

    Unlike a search hit, a missing URL stays ``None``: playlists may come from
    non-YouTube extractors, where a made-up watch URL would be wrong.
    """
    return {
        "id": entry.get("id"),
        "title": entry.get("title"),
        "webpage_url": _entry_url(entry),
        "duration": entry.get("duration"),
    }


def youtube_playlist_info(
    url: str,
    *,
    playlist_items: str | None = None,
    flat: bool = True,
    extra_opts: dict | None = None,
    cookies_file: CookiesFile = None,
) -> dict[str, Any]:
    """Fetch a playlist's per-video metadata without downloading.

    Returns a dict with playlist-level fields (``playlist_id``, ``playlist_title``,
    ``webpage_url``, ``uploader``, ``count``) and an ``entries`` list. With
    ``flat=True`` (default) extraction is fast/shallow (each entry has at least
    ``id``, ``title``, ``url``); with ``flat=False`` each entry is fully resolved
    and trimmed to :data:`_INFO_FIELDS` (slower, but includes duration/fps/etc.).

    Args:
        url: The playlist URL.
        playlist_items: yt-dlp ``--playlist-items`` selector, 1-based, e.g.
            ``"2:"`` (all but the first), ``"2"`` (only the 2nd), ``"1:5,8"``.
        flat: Shallow vs full per-entry extraction.
        extra_opts: Additional raw yt-dlp options (merged last).
        cookies_file: See :func:`download_youtube_video`.
    """
    opts: dict[str, Any] = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": "in_playlist" if flat else False,
        "ignoreerrors": True,
    }
    if playlist_items:
        opts["playlist_items"] = playlist_items
    info = _extract_info(url, opts, extra_opts=extra_opts, cookies_file=cookies_file)

    raw_entries = (info.get("entries") if info else None) or []
    if flat:
        entries = [_flat_playlist_entry(e) for e in raw_entries if e]
    else:
        entries = [trim_info(e) for e in raw_entries if e]
    return {
        "playlist_id": (info or {}).get("id"),
        "playlist_title": (info or {}).get("title"),
        "webpage_url": (info or {}).get("webpage_url"),
        "uploader": (info or {}).get("uploader"),
        "count": len(entries),
        "entries": entries,
    }


def download_youtube_playlist(
    url: str,
    *,
    download_dir: PathLike | None = None,
    playlist_items: str | None = None,
    skip_first: bool = False,
    title_reject: str | None = None,
    download_archive: PathLike | None = None,
    fmt: str = "bestvideo+bestaudio/best",
    merge_to: str | None = "mp4",
    filename_template: str = DEFAULT_OUTTMPL,
    write_info_json: bool = True,
    write_thumbnail: bool = False,
    write_description: bool = False,
    write_subtitles: bool = False,
    write_auto_subtitles: bool = False,
    subtitle_langs: tuple[str, ...] = ("en",),
    cookies_from_browser: str | tuple | None = None,
    extractor_args: dict | None = None,
    quiet: bool = True,
    extra_opts: dict | None = None,
    cookies_file: CookiesFile = None,
    pace: Pace | str | None = None,
    item_folders: bool = False,
    embed_metadata: bool = False,
    on_subtitle_error: OnSubtitleError = "warn",
) -> list[DownloadResult]:
    """Download all (or a selected subset of) a YouTube playlist's videos.

    Simplest use: ``download_youtube_playlist(url)`` → every video downloaded best
    quality merged to mp4 into ``download_dir`` (default ``~/Downloads``), each with
    its ``*.info.json`` sidecar (``write_info_json`` defaults to ``True`` here, since
    a playlist download is usually an archival operation).

    Selecting a subset (yt-dlp ``--playlist-items`` is **1-based**):

        # skip the first ("PV"/intro) entry, keep the rest
        download_youtube_playlist(url, skip_first=True)         # -> playlist_items="2:"
        download_youtube_playlist(url, playlist_items="2:")     # same, explicit
        download_youtube_playlist(url, playlist_items="2")      # only the 2nd video
        download_youtube_playlist(url, title_reject="PV")       # skip entries whose title contains "PV"

    Args:
        url: The playlist URL.
        download_dir: Destination directory (default :func:`default_download_dir`).
        playlist_items: yt-dlp item selector (1-based; ``"2:"``, ``"2"``, ``"1:5,8"``).
        skip_first: Convenience for ``playlist_items="2:"`` (ignored if
            ``playlist_items`` is given).
        title_reject: Skip entries whose (case-insensitive) title contains this
            substring — more robust than a positional skip if ordering changes.
        download_archive: Path to a yt-dlp archive file recording downloaded ids,
            making re-runs idempotent/resumable.
        fmt: yt-dlp format selector (default best video + best audio).
        merge_to: Container to merge into (default ``"mp4"``; needs ffmpeg).
        filename_template: yt-dlp output template (default
            ``"%(title)s (%(id)s).%(ext)s"``).
        write_info_json: Save each video's ``*.info.json`` (default ``True``).
        write_thumbnail, write_description, write_subtitles, write_auto_subtitles,
        subtitle_langs: As in :func:`download_youtube_video`.
        cookies_from_browser: Browser to read cookies from for bot-detection /
            age / region issues, e.g. ``"safari"`` or ``("chrome", "Profile 1")``.
        extractor_args: yt-dlp ``extractor_args`` (e.g.
            ``{"youtube": {"player_client": ["web_safari"]}}``).
        quiet: Suppress yt-dlp console output.
        extra_opts: Any additional raw yt-dlp options (merged last, so they win).
        cookies_file: As in :func:`download_youtube_video`; an explicit
            ``cookies_from_browser`` takes precedence over the default file.
        pace: Be gentle with YouTube: a :class:`~yb.download.pacing.Pace` or a
            preset name (``"polite"``: sleep 20-60 s between items, 1 s between
            requests, 4 MB/s cap). Default ``None`` adds nothing. Raw yt-dlp
            options in ``extra_opts`` win over it.
        item_folders: Put each item in its own folder ``001_<id>/<id>.<ext>``
            (the number is the 1-based playlist position, stable under
            ``playlist_items``), sidecars beside it under flat id-keyed names.
            Incompatible with a custom ``filename_template``.
        embed_metadata: Write title/artist/etc. into the media file (yt-dlp
            ``--embed-metadata``; needs ffmpeg).
        on_subtitle_error: When only an item's subtitle fetch fails (yt-dlp
            would otherwise drop the item): ``"warn"`` (default) warns and
            downloads that item without subtitles, in place (its result carries
            ``subtitles_error``); ``"raise"`` stops the run at the first
            such item (no further item is fetched) and raises
            :class:`PlaylistSubtitleError`, carrying the items that did
            download before it.

    Audio only: pass ``fmt="bestaudio/best", merge_to=None`` (keeps the source
    stream, e.g. ``.m4a``, without re-encoding).

    Raises:
        RateLimitedError: On HTTP 429 or a "confirm you're not a bot" wall, with
            a backoff hint. (Per-item failures under ``ignoreerrors`` are skipped.)
        PlaylistSubtitleError: Some items' subtitles failed and
            ``on_subtitle_error="raise"`` (the run stops at the first such item, so
            ``failures`` has one entry). When a failure was a 429 / bot check it
            is the subclass :class:`PlaylistRateLimitedError`, which is also a
            ``RateLimitedError`` (so ``except RateLimitedError`` catches it).

    Returns:
        A list of :class:`DownloadResult`, one per successfully-downloaded entry,
        in playlist order. Entries skipped by selection/filter or that failed
        (under ``ignoreerrors``) are omitted.
    """
    out_dir = _output_dir(download_dir)

    _check_choice("on_subtitle_error", on_subtitle_error, _ON_SUBTITLE_ERROR_CHOICES)
    if playlist_items is None and skip_first:
        playlist_items = "2:"
    if item_folders:
        if filename_template != DEFAULT_OUTTMPL:
            raise ValueError(
                "item_folders=True sets the filename template; "
                "drop filename_template (or drop item_folders)"
            )
        filename_template = ITEM_FOLDER_OUTTMPL

    opts: dict[str, Any] = {
        "format": fmt,
        "outtmpl": str(out_dir / filename_template),
        "noplaylist": False,
        "ignoreerrors": "only_download",
        "quiet": quiet,
        "writeinfojson": write_info_json,
        "writethumbnail": write_thumbnail,
        "writedescription": write_description,
        "writesubtitles": write_subtitles,
        "writeautomaticsub": write_auto_subtitles,
        "subtitleslangs": list(subtitle_langs),
    }
    if merge_to:
        opts["merge_output_format"] = merge_to
    if playlist_items:
        opts["playlist_items"] = playlist_items
    if download_archive:
        opts["download_archive"] = str(Path(download_archive).expanduser())
    if cookies_from_browser:
        opts["cookiesfrombrowser"] = _coerce_cookies_from_browser(cookies_from_browser)
    if extractor_args:
        opts["extractor_args"] = extractor_args
    opts.update(pace_opts(pace))
    if title_reject:
        opts["match_filter"] = _reject_title_filter(title_reject)
    if embed_metadata:
        opts["postprocessors"] = [
            *opts.get("postprocessors", []),
            {"key": "FFmpegMetadata", "add_metadata": True},
        ]

    with (
        explain_rate_limit(),
        youtube_dl(
            opts,
            extra_opts=extra_opts,
            cookies_file=cookies_file,
            cookies_from_browser=cookies_from_browser,
        ) as ydl,
    ):
        processed: list[dict] = []
        failures = install_subtitle_fallback(
            ydl,
            on_subtitle_error=on_subtitle_error,
            stop_at_first=True,
            processed=processed,
        )
        stop = _stop_exception() if on_subtitle_error == "raise" else ()
        try:
            info = ydl.extract_info(url, download=True)
        except stop:  # raise-policy: no more items, no more budget spent
            info = {"entries": processed}

    errors = {f.video_id: f.error for f in failures}
    results: list[DownloadResult] = []
    for entry in (info.get("entries") if info else None) or []:
        if not entry:
            continue  # selection/filter skipped it, or it failed under ignoreerrors
        path = resolve_output_path(entry, ydl, out_dir, merge_to)
        sidecars = _collect_sidecars(
            entry,
            path,
            info_json=write_info_json,
            thumbnail=write_thumbnail,
            description=write_description,
            subtitles=write_subtitles or write_auto_subtitles,
        )
        result = DownloadResult(
            path=path,
            info=trim_info(entry),
            sidecars=sidecars,
            subtitles_error=errors.get(entry.get("id")),
        )
        results.append(result)
    if failures and on_subtitle_error == "raise":
        blocked = any(BLOCK_PATTERNS.search(f.error) for f in failures)
        raise (PlaylistRateLimitedError if blocked else PlaylistSubtitleError)(
            results, failures
        )
    return results


@dataclass(frozen=True)
class SubtitleFailure:
    """An item whose subtitle fetch failed (see :func:`install_subtitle_fallback`)."""

    video_id: str
    error: str


@lru_cache(maxsize=None)
def _stop_exception() -> type[Exception]:
    """The exception that ends a playlist run at the first subtitle failure.

    A ``yt_dlp.utils.DownloadCancelled`` is the one kind yt-dlp re-raises even
    under ``ignoreerrors``. Built on first use: yt-dlp is imported lazily.
    """
    from yt_dlp.utils import DownloadCancelled

    return type("SubtitleFailureStop", (DownloadCancelled,), {})


class PlaylistSubtitleError(RuntimeError):
    """Some playlist items' subtitles failed (``on_subtitle_error="raise"``).

    Attributes:
        results: The items that did download.
        failures: The :class:`SubtitleFailure` of each item that did not.
    """

    def __init__(self, results: list[DownloadResult], failures: list[SubtitleFailure]):
        self.results, self.failures = results, failures
        super().__init__(
            f"subtitles failed for {len(failures)} item(s): "
            + _describe_failures(failures)
        )


class PlaylistRateLimitedError(PlaylistSubtitleError, RateLimitedError):
    """A :class:`PlaylistSubtitleError` where YouTube refused (429 / bot check) the captions.

    Caught by ``except RateLimitedError`` (back off) as well as by
    ``except PlaylistSubtitleError`` (the partial ``results`` and ``failures``).
    """


def _describe_failures(failures: list[SubtitleFailure]) -> str:
    return "; ".join(f"{f.video_id}: {f.error}" for f in failures)


def _plumbing_with_ytdlp() -> tuple[str, ...]:
    """:data:`~yb.download.warn.PLUMBING_FILES` plus yt-dlp's package, when imported.

    A warning raised from inside a yt-dlp callback must still name the caller.
    """
    ytdlp_file = getattr(sys.modules.get("yt_dlp"), "__file__", None)
    if not ytdlp_file:
        return PLUMBING_FILES
    return (*PLUMBING_FILES, str(Path(ytdlp_file).parent))


def install_subtitle_fallback(
    ydl: Any,
    *,
    on_subtitle_error: OnSubtitleError,
    stop_at_first: bool = False,
    processed: Optional[list] = None,
) -> list[SubtitleFailure]:
    """Make ``ydl`` survive a failed subtitle fetch; returns the failures as they happen.

    Wraps ``ydl.process_info`` (called once per video, with the formats already
    chosen), so the retry happens in place: same item, same filename and order,
    no second extraction. Failures are keyed by video id (a video listed twice
    in a playlist marks both rows). On a failure of the subtitle fetch only:

    - ``"warn"``: warn, then process the item again: first with the subtitle
      languages already written (their text handed to yt-dlp, which writes them
      again with no fetch and moves them with the video, also out of a
      ``paths: {"temp": ...}`` dir), then, if that fails too, with subtitles off. What ``process_info`` did once already for the item
      (its ``"video"`` pre-processors, such as ``parse_metadata``, and the
      ``--print``-style printings) is not done again;
    - ``"raise"``: re-raise (a 429 as :class:`~yb.download.RateLimitedError`
      saying only the subtitles were refused). Under ``ignoreerrors`` yt-dlp
      then skips the item, which the recorded failure still names. With
      ``stop_at_first`` the run ends there instead (:func:`_stop_exception`,
      which the caller catches), and every item processed before it is appended
      to ``processed``.
    """
    failures: list[SubtitleFailure] = []
    process_info = ydl.process_info

    def subtitle_error(exc) -> str:
        error = _subtitle_failure(exc)
        if error is None:
            raise exc
        return error

    def with_fallback(info_dict):
        downloads = getattr(ydl, "_num_downloads", None)
        try:
            result = process_info(info_dict)
            if processed is not None:
                processed.append(dict(info_dict))  # yt-dlp clears it afterwards
            return result
        except Exception as exc:
            error = subtitle_error(exc)
            failures.append(SubtitleFailure(info_dict.get("id") or "", error))
            if on_subtitle_error == "raise":
                if stop_at_first:
                    raise _stop_exception()(error) from exc
                if BLOCK_PATTERNS.search(error):
                    raise RateLimitedError(
                        f"Only the subtitles were refused ({error}); "
                        "on_subtitle_error='warn' downloads the video without them."
                    ) from exc
                raise
        requested = info_dict.get("requested_subtitles") or {}
        written = _written_subtitles(requested)
        kept = (
            f"only the subtitles {sorted(written)}" if written else "without subtitles"
        )
        try:  # a warning filter set to "error" must not drop the video
            warn_at_caller(
                f"Downloading {kept}: {error}", plumbing=_plumbing_with_ytdlp()
            )
        except UserWarning:
            pass

        def again():  # the same item, as the same download (autonumber, max_downloads)
            if isinstance(downloads, int):
                ydl._num_downloads = downloads
            return process_info(info_dict)

        with _quiet_retry(ydl):
            if written:  # rewritten from memory: no fetch, under any `overwrites`
                info_dict["requested_subtitles"] = written
                try:
                    return again()
                except Exception as exc:
                    subtitle_error(exc)
                info_dict["requested_subtitles"] = {
                    lang: {k: v for k, v in sub.items() if k != "filepath"}
                    if sub
                    and sub.get("filepath")
                    and not os.path.isfile(sub["filepath"])
                    else sub
                    for lang, sub in requested.items()
                }
            with _subtitles_off(ydl):
                return again()

    ydl.process_info = with_fallback
    return failures


def _written_subtitles(requested: dict) -> dict:
    """The ``requested_subtitles`` entries already on disk, each carrying its text as
    ``data``, so yt-dlp writes it again from memory (and records its move) instead of
    fetching it: by default it deletes a file it finds (``overwrites``) and refetches."""
    written = {}
    for lang, sub in requested.items():
        path = (sub or {}).get("filepath")
        if path and os.path.isfile(path):
            written[lang] = {**sub, "data": Path(path).read_text(encoding="utf-8")}
    return written


@contextmanager
def _subtitles_off(ydl: Any):
    """``ydl`` with subtitle writing off, its params restored after."""
    saved = {key: ydl.params.get(key) for key in _SUBTITLE_OPT_KEYS}
    ydl.params.update(dict.fromkeys(_SUBTITLE_OPT_KEYS, False))
    try:
        yield
    finally:
        ydl.params.update(saved)


@contextmanager
def _quiet_retry(ydl: Any):
    """``ydl`` without what ``process_info`` does as it starts an item: its ``"video"``
    pre-processors and the forced printings (restored after)."""
    params = ydl.params
    flags = {k: params[k] for k in _FORCED_PRINT_FLAGS if k in params}
    templates = {
        k: params[k] for k in _PRINT_TEMPLATE_KEYS if isinstance(params.get(k), dict)
    }
    pps = getattr(ydl, "_pps", None)
    video_pps = pps.get("video") if isinstance(pps, dict) else None
    params.update(dict.fromkeys(flags, False))
    for key, by_when in templates.items():
        params[key] = {w: t for w, t in by_when.items() if w != "video"}
    if video_pps is not None:
        pps["video"] = []
    try:
        yield
    finally:
        params.update(flags)
        params.update(templates)
        if video_pps is not None:
            pps["video"] = video_pps


def _coerce_cookies_from_browser(value: str | tuple) -> tuple:
    """Normalize ``cookies_from_browser`` into yt-dlp's ``cookiesfrombrowser`` tuple."""
    if isinstance(value, str):
        return (value,)
    return tuple(value)


def _reject_title_filter(substring: str):
    """Build a yt-dlp ``match_filter`` that skips entries whose title contains ``substring``."""
    needle = substring.lower()

    def _filter(info_dict, *, incomplete=False):
        title = (info_dict.get("title") or "").lower()
        if needle in title:
            return f"skipping {info_dict.get('title')!r}: title matches reject {substring!r}"
        return None

    return _filter


def resolve_output_path(info, ydl, out_dir: Path, merge_to: str | None) -> Path:
    """Best-effort resolution of the final media path yt-dlp produced."""
    downloads = info.get("requested_downloads")
    if downloads and downloads[0].get("filepath"):
        return Path(downloads[0]["filepath"])
    name = ydl.prepare_filename(info)
    p = Path(name)
    if merge_to and p.suffix.lower() != f".{merge_to.lower()}":
        merged = p.with_suffix(f".{merge_to}")
        if merged.exists():
            return merged
    return p


def _collect_sidecars(
    info,
    media_path: Path,
    *,
    info_json: bool,
    thumbnail: bool,
    description: bool,
    subtitles: bool,
) -> dict[str, Any]:
    stem = media_path.with_suffix("")

    def sibling(ext: str) -> Path:
        # Not ``stem.with_suffix``: a dot in the name ("... [7.9-8.75]") is not an extension.
        return stem.with_name(stem.name + ext)

    out: dict[str, Any] = {}
    if info_json:
        cand = sibling(".info.json")
        if cand.exists():
            out["info_json"] = cand
    if description:
        cand = sibling(".description")
        if cand.exists():
            out["description"] = cand
    if thumbnail:
        for ext in (".jpg", ".webp", ".png"):
            cand = sibling(ext)
            if cand.exists():
                out["thumbnail"] = cand
                break
    if subtitles:
        subs = sorted(
            media_path.parent.glob(f"{glob_escape(stem.name)}.*.srt")
        ) + sorted(media_path.parent.glob(f"{glob_escape(stem.name)}.*.vtt"))
        if subs:
            out["subtitles"] = subs
    return out


def glob_escape(name: str) -> str:
    """Escape glob metacharacters in a literal filename stem."""
    return (
        name.replace("[", "[[]")
        .replace("]", "[]]")
        .replace("*", "[*]")
        .replace("?", "[?]")
    )


def trim_info(info: dict | None) -> dict[str, Any]:
    """The known fields of a downloader ``info`` dict that are present (``{}`` for none)."""
    if not info:
        return {}
    return {k: info.get(k) for k in _INFO_FIELDS if info.get(k) is not None}
