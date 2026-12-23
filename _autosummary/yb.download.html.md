# yb.download

Media download (yt-dlp) — fetch videos, audio, and their metadata.

A separate, optionally-installed module (`pip install 'yb[download]'`).
Common use:

```pycon
>>> from yb.download import download_youtube_video
>>> result = download_youtube_video("https://youtu.be/PRa9ciOe-us")
>>> print(result.path, result.video_id)
```

For audio only — e.g. to feed a transcription or podcast workflow — use
[`download_youtube_audio()`](#yb.download.download_youtube_audio), which keeps the source format by default and
converts only when you ask it to (conversion needs ffmpeg):

```pycon
>>> from yb.download import download_youtube_audio
>>> ep = download_youtube_audio(url, audio_format="mp3")
```

For sound or clip sourcing, fetch just a span (seconds or `"mm:ss"`; needs
ffmpeg, see [`yb.download.ranges`](yb.download.ranges.html.md#module-yb.download.ranges)). The span is recorded in
`result.info["download_range"]` for provenance:

```pycon
>>> clip = download_youtube_audio(url, start="0:07.9", end="0:08.75")
```

To find *where* in a video something is without downloading it, fetch its
storyboard (the seek-bar thumbnails, [`yb.download.storyboards`](yb.download.storyboards.html.md#module-yb.download.storyboards)):

```pycon
>>> board = youtube_storyboard(url)
>>> for t, image in board.frames(): ...
```

To go from a name to a download, search first ([`search_youtube()`](#yb.download.search_youtube)):

```pycon
>>> from yb.download import search_youtube
>>> hits = search_youtube("hanuman chalisa", limit=3)
>>> download_youtube_audio(hits[0].url)
```

YouTube’s Creative Commons filter is the uploader’s declaration; to check it, pass the hits
you kept to [`with_licenses()`](#yb.download.with_licenses) (one info request per hit), which keeps those whose full
info declares a matching `license`:

```pycon
>>> reusable = with_licenses(search_youtube("footwork", creative_commons=True))
```

A service turning user-supplied links into audio uses
[`download_audio_bounded()`](#yb.download.download_audio_bounded): duration and size caps, mp3 output, and a
copyright notice, with the caps immune to caller `extra_opts`.

YouTube downloads need a JavaScript runtime (Deno) and yt-dlp’s solver
scripts; [`check_requirements()`](#yb.download.check_requirements) (or `yb check`) says what’s missing and
how to install it. The first download in a process runs it and warns.

### Functions

| [`youtube_storyboard`](#yb.download.youtube_storyboard)(url, \*[, format_id, ...])      | Fetch a video's storyboard (metadata plus its sprite sheets; no video).          |
|-----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------|
| [`storyboard_formats`](#yb.download.storyboard_formats)(info)                           | The storyboard formats in a yt-dlp info dict, largest first.                     |
| [`download_youtube_video`](#yb.download.download_youtube_video)(url, \*[, ...])             | Download a YouTube video to `download_dir` (default `~/Downloads`).              |
| [`download_youtube_audio`](#yb.download.download_youtube_audio)(url, \*[, ...])             | Download only a video's audio (no video stream).                                 |
| [`download_youtube_subtitles`](#yb.download.download_youtube_subtitles)(url, \*[, ...])         | Download only a video's subtitles (no media); returns the files written.         |
| [`youtube_video_info`](#yb.download.youtube_video_info)(url, \*[, extra_opts, ...])     | Fetch a video's metadata without downloading it.                                 |
| [`download_youtube_playlist`](#yb.download.download_youtube_playlist)(url, \*[, ...])          | Download all (or a selected subset of) a YouTube playlist's videos.              |
| [`youtube_playlist_info`](#yb.download.youtube_playlist_info)(url, \*[, ...])              | Fetch a playlist's per-video metadata without downloading.                       |
| [`search_youtube`](#yb.download.search_youtube)(query, \*[, limit, sp, ...])        | Search YouTube by name; returns up to `limit` hits, best match first.            |
| [`with_licenses`](#yb.download.with_licenses)(hits, \*[, matching, on_error, ...]) | The `hits` whose full info declares a licence matching `matching`, in order.     |
| [`download_audio_bounded`](#yb.download.download_audio_bounded)(url, \*, download_dir)      | Download the audio of one video link as mp3, refusing what exceeds the caps.     |
| [`require_http_url`](#yb.download.require_http_url)(url)                              | Default target check: an http(s) URL with a host.                                |
| [`install_subtitle_fallback`](#yb.download.install_subtitle_fallback)(ydl, \*, ...[, ...])     | Make `ydl` survive a failed subtitle fetch; returns the failures as they happen. |
| [`default_download_dir`](#yb.download.default_download_dir)()                             | Resolve the default download directory (`$YB_DOWNLOAD_DIR` or `~/Downloads`).    |
| [`convert_audio`](#yb.download.convert_audio)(src, audio_format, \*[, ...])        | Convert `src` to `audio_format`, returning the resulting path.                   |
| [`check_requirements`](#yb.download.check_requirements)(\*[, warn, which, ...])         | Check what YouTube downloads need, and say how to fix what's missing.            |
| [`check_cookies`](#yb.download.check_cookies)([cookies_file, probe_url, ...])      | Problems with the cookies downloads would use (empty when they work).            |
| [`check_po_token_server`](#yb.download.check_po_token_server)([base_url, urlopen, ...])    | Problems reaching the PO-token provider's server (`GET <base_url>/ping`).        |
| [`find_js_runtime`](#yb.download.find_js_runtime)(\*[, which, search_dirs])          | Find Deno on `PATH`, else in its standard install location.                      |
| [`parse_timestamp`](#yb.download.parse_timestamp)(value)                             | Seconds from a number or a `"[[h:]m:]s[.fraction]"` string.                      |

### Classes

| [`Storyboard`](#yb.download.Storyboard)(video_id, url, title, duration, ...)   | A video's storyboard: its sheets, their tiling, and the video's identity and licence.                                                 |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| [`StoryboardSheet`](#yb.download.StoryboardSheet)(start, duration, image_bytes)     | One sprite sheet: `rows` x `columns` frames covering `duration` s from `start`.                                                       |
| [`LicensedHit`](#yb.download.LicensedHit)(id, title, duration, channel, url)    | A [`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit) with the `license` its full info declares. |
| [`AudioDownload`](#yb.download.AudioDownload)(path, title, duration_s, ...)       | A bounded audio download.                                                                                                             |
| [`SearchHit`](#yb.download.SearchHit)(id, title, duration, channel, url)      | One row of [`search_youtube()`](#yb.download.search_youtube) (flat extraction: no per-video fetch).                   |
| [`SubtitleFailure`](#yb.download.SubtitleFailure)(video_id, error)                  | An item whose subtitle fetch failed (see [`install_subtitle_fallback()`](#yb.download.install_subtitle_fallback)).               |
| [`DownloadResult`](#yb.download.DownloadResult)(path, info[, sidecars, ...])       | Outcome of a download.                                                                                                                |
| [`JsRuntime`](#yb.download.JsRuntime)(name, path, on_path)                    | A JavaScript runtime found for yt-dlp.                                                                                                |
| [`Pace`](#yb.download.Pace)([sleep_interval, max_sleep_interval, ...])   | How gently to talk to YouTube.                                                                                                        |
| [`TimeRange`](#yb.download.TimeRange)([start, end])                           | A span of a video, in seconds.                                                                                                        |

### Exceptions

| [`AudioLimitError`](#yb.download.AudioLimitError)                             | The source exceeds a cap (duration, size or time); nothing is left on disk.                                                    |
|----------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| [`AudioSourceError`](#yb.download.AudioSourceError)                            | yt-dlp could not get audio from the link (unsupported, unavailable, ...).                                                      |
| [`AudioTargetError`](#yb.download.AudioTargetError)                            | `validate_target` refused a URL: the link, or one yt-dlp was about to fetch.                                                   |
| [`AddressRefusedError`](#yb.download.AddressRefusedError)                         | `validate_target` refused the address a connection was about to use.                                                           |
| [`PlaylistSubtitleError`](#yb.download.PlaylistSubtitleError)(results, failures)    | Some playlist items' subtitles failed (`on_subtitle_error="raise"`).                                                           |
| [`PlaylistRateLimitedError`](#yb.download.PlaylistRateLimitedError)(results, failures) | A [`PlaylistSubtitleError`](#yb.download.PlaylistSubtitleError) where YouTube refused (429 / bot check) the captions. |
| [`AudioConversionError`](#yb.download.AudioConversionError)                        | Raised when audio could not be converted to the requested format.                                                              |
| [`DownloadRequirementWarning`](#yb.download.DownloadRequirementWarning)                  | A download prerequisite (JS runtime, solver scripts) looks missing.                                                            |
| [`RateLimitedError`](#yb.download.RateLimitedError)                            | YouTube refused the request (HTTP 429 or a "confirm you're not a bot" wall).                                                   |

### *exception* yb.download.AddressRefusedError

Bases: [`AudioTargetError`](yb.download.bounded.html.md#yb.download.bounded.AudioTargetError), [`OSError`](https://docs.python.org/3/builtins/exceptions.html#OSError)

`validate_target` refused the address a connection was about to use.

Also an `OSError`, so the HTTP layer treats it as a failed connection (no
retry on another request handler) and yt-dlp wraps it as a transport error.

### *exception* yb.download.AudioConversionError

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Raised when audio could not be converted to the requested format.

### *class* yb.download.AudioDownload(path, title, duration_s, notice, info)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A bounded audio download.

#### path

The mp3 file, alone in its own directory. The caller owns the
directory (`path.parent`): move the file, then remove it.

* **Type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### title

The source’s title, or the file stem when it has none.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### duration_s

Length in seconds, `None` when the source did not say.

* **Type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### notice

The copyright notice to store with the file.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### info

Trimmed source metadata (see `DownloadResult.info`).

* **Type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *exception* yb.download.AudioLimitError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

The source exceeds a cap (duration, size or time); nothing is left on disk.

### *exception* yb.download.AudioSourceError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

yt-dlp could not get audio from the link (unsupported, unavailable, …).

### *exception* yb.download.AudioTargetError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

`validate_target` refused a URL: the link, or one yt-dlp was about to fetch.

### *exception* yb.download.DownloadRequirementWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

A download prerequisite (JS runtime, solver scripts) looks missing.

### *class* yb.download.DownloadResult(path, info, sidecars=dict(), subtitles_error=None, media_error=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome of a download.

#### path

The downloaded media file; `None` when the media was refused and only
the subtitles were fetched (`on_media_refused="subtitles"`).

* **Type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### info

A trimmed metadata dict (see `_INFO_FIELDS`).

* **Type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### sidecars

Map of extra artifacts written (`info_json`, `thumbnail`,
`description`, `subtitles` → path(s)).

* **Type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### subtitles_error

Why some or all of the requested subtitles are missing,
when the video was downloaded without them
(`on_subtitle_error="warn"`); fetch them later with
[`download_youtube_subtitles()`](#yb.download.download_youtube_subtitles).

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### media_error

Why there is no media (yt-dlp’s message), when `path` is `None`.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### *property* video_id *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The YouTube video id.

### *class* yb.download.JsRuntime(name, path, on_path)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A JavaScript runtime found for yt-dlp.

#### name

yt-dlp’s key for the runtime (e.g. `"deno"`).

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### path

The executable.

* **Type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### on_path

Whether yt-dlp would find it by name on `PATH` unaided.

* **Type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### *class* yb.download.LicensedHit(id, title, duration, channel, url, view_count=None, upload_date=None, license=None)

Bases: [`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit)

A [`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit) with the `license` its full info declares.

### *class* yb.download.Pace(sleep_interval=None, max_sleep_interval=None, sleep_requests=None, limit_rate=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How gently to talk to YouTube.

#### sleep_interval

Seconds to sleep before each download (yt-dlp
`sleep_interval`); with `max_sleep_interval` a random value in
between is used.

* **Type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### max_sleep_interval

Upper bound of the random sleep.

* **Type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### sleep_requests

Seconds to sleep between metadata requests
(yt-dlp `sleep_interval_requests`).

* **Type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### limit_rate

Maximum download rate, e.g. `"4M"` or `"500K"` (bytes/s).

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *exception* yb.download.PlaylistRateLimitedError(results, failures)

Bases: [`PlaylistSubtitleError`](yb.download.youtube.html.md#yb.download.youtube.PlaylistSubtitleError), [`RateLimitedError`](yb.download.pacing.html.md#yb.download.pacing.RateLimitedError)

A [`PlaylistSubtitleError`](#yb.download.PlaylistSubtitleError) where YouTube refused (429 / bot check) the captions.

Caught by `except RateLimitedError` (back off) as well as by
`except PlaylistSubtitleError` (the partial `results` and `failures`).

### *exception* yb.download.PlaylistSubtitleError(results, failures)

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Some playlist items’ subtitles failed (`on_subtitle_error="raise"`).

#### results

The items that did download.

#### failures

The [`SubtitleFailure`](#yb.download.SubtitleFailure) of each item that did not.

### *exception* yb.download.RateLimitedError

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

YouTube refused the request (HTTP 429 or a “confirm you’re not a bot” wall).

### *class* yb.download.SearchHit(id, title, duration, channel, url, view_count=None, upload_date=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One row of [`search_youtube()`](#yb.download.search_youtube) (flat extraction: no per-video fetch).

`duration` is in seconds and may be `None` (live streams, some results),
as may `view_count`.

`upload_date` is an ISO date (`"2026-11-13"`) when yt-dlp’s flat listing
carries `upload_date` or a `timestamp`/`release_timestamp`, else `None`.
YouTube’s results page usually shows only “3 weeks ago”, which yt-dlp does
not turn into a date, so expect `None` often; `youtube_video_info` has
the exact date.

### *class* yb.download.Storyboard(video_id, url, title, duration, license, format_id, width, height, rows, columns, sheets=(), uploader=None, channel=None, channel_url=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A video’s storyboard: its sheets, their tiling, and the video’s identity and licence.

#### frame_times()

The start time of every frame, in order (what [`frames()`](#yb.download.Storyboard.frames) yields).

```pycon
>>> sheet = StoryboardSheet(start=0.0, duration=8.0, image_bytes=b"")
>>> board = Storyboard("v", "u", None, 10.0, None, "sb0", 4, 2, 2, 2,
...                    sheets=(sheet, StoryboardSheet(8.0, 8.0, b"")))
>>> board.frame_times()
[0.0, 2.0, 4.0, 6.0, 8.0]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

#### frames()

`(t, image)` for every frame: `t` in seconds, `image` a PIL image.

Needs `pillow`. Tiles past the video’s end (a last sheet’s padding) are
skipped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

#### uploader *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)* *= None*

Who published the video, for attribution (yt-dlp’s `uploader`,
`channel` and `channel_url`); `None` when YouTube does not say.

### *class* yb.download.StoryboardSheet(start, duration, image_bytes)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One sprite sheet: `rows` x `columns` frames covering `duration` s from `start`.

### *class* yb.download.SubtitleFailure(video_id, error)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

An item whose subtitle fetch failed (see [`install_subtitle_fallback()`](#yb.download.install_subtitle_fallback)).

### *class* yb.download.TimeRange(start=0.0, end=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A span of a video, in seconds. `end=None` means “to the end”.

#### as_info()

The span as recorded on a result’s `info` (for provenance).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### *property* label *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

`"7.9-8.75"` or `"30-end"`.

* **Type:**
  Compact, filename-safe form

#### *classmethod* of(`*`, start=None, end=None)

Build from user input; `None` when neither bound is given.

* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – On a bad timestamp, or `end` not after `start`.
* **Return type:**
  [`TimeRange`](yb.download.ranges.html.md#yb.download.ranges.TimeRange) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### yb.download.check_cookies(cookies_file=None, \*, probe_url='https://www.youtube.com/watch?v=jNQXAC9IVRw', fetch_info=<function \_probe_info>)

Problems with the cookies downloads would use (empty when they work).

Checks that the file holds a logged-in session, then reads `probe_url`
with it (one metadata fetch; yt-dlp works on a copy, so the file is left as
it was). With no file configured there is nothing to check.

* **Parameters:**
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – As in [`download_youtube_video()`](#yb.download.download_youtube_video).
  * **probe_url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A public video every working setup can read.
  * **fetch_info** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – `(url, *, cookies_file, extra_opts)` metadata fetcher; a
    fake in tests.
* **Returns:**
  no or a missing file where one was named,
  not a logged-in session, rotated or expired, refused by the bot check,
  or the probe failed for another reason.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### yb.download.check_po_token_server(base_url='http://127.0.0.1:4416', \*, urlopen=<function urlopen>, timeout_s=3)

Problems reaching the PO-token provider’s server (`GET <base_url>/ping`).

The plugin alone does nothing: without its server, yt-dlp warns and carries
on without tokens.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### yb.download.check_requirements(\*, warn=True, which=<function which>, search_dirs=None, find_spec=<function find_spec>, run=<function run>, import_module=<function import_module>, check_deno_version=True)

Check what YouTube downloads need, and say how to fix what’s missing.

Never raises. Each problem is a message ending with the fix.

* **Parameters:**
  * **warn** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also emit each problem as a [`DownloadRequirementWarning`](#yb.download.DownloadRequirementWarning).
  * **which** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – See [`find_js_runtime()`](#yb.download.find_js_runtime).
  * **search_dirs** ([`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – See [`find_js_runtime()`](#yb.download.find_js_runtime).
  * **find_spec** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`object`](https://docs.python.org/3/builtins/functions.html#object) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Module lookup for `has_module()`.
  * **run** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`CompletedProcess`](https://docs.python.org/3/library/subprocess.html#subprocess.CompletedProcess)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Subprocess runner for `deno_version()`.
  * **import_module** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`object`](https://docs.python.org/3/builtins/functions.html#object)]) – Importer for `min_deno_version()`.
  * **check_deno_version** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also run `deno --version` and compare it with
    yt-dlp’s minimum. The download preflight turns this off: it spawns
    a process, which belongs in an explicit check, not in a download.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  The problems found; empty when downloads should work.

### yb.download.convert_audio(src, audio_format, `*`, output=None, bitrate=None, overwrite=True, extra_ffmpeg_args=())

Convert `src` to `audio_format`, returning the resulting path.

* **Parameters:**
  * **src** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)) – The audio file to convert.
  * **audio_format** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Target format as an extension (`"mp3"`, `".wav"`, …).
  * **output** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination path. Defaults to `src` with the new extension.
  * **bitrate** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Target bitrate for lossy formats (e.g. `"320k"`). Defaults to
    `DEFAULT_LOSSY_BITRATE`; ignored for `LOSSLESS_FORMATS`.
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Overwrite `output` if it already exists.
  * **extra_ffmpeg_args** ([`Iterable`](https://docs.python.org/3/library/typing.html#typing.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Raw ffmpeg arguments, appended last so they win.
* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
* **Returns:**
  The converted file’s path — or `src` unchanged when it is already in
  the target format (no pointless re-encode, no generation loss).
* **Raises:**
  * [**FileNotFoundError**](https://docs.python.org/3/builtins/exceptions.html#FileNotFoundError) – If `src` does not exist.
  * [**AudioConversionError**](#yb.download.AudioConversionError) – If ffmpeg is missing, or the conversion fails.

### yb.download.default_download_dir()

Resolve the default download directory (`$YB_DOWNLOAD_DIR` or `~/Downloads`).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### yb.download.download_audio_bounded(url, \*, download_dir, max_bytes=83886080, max_duration_s=2700, timeout_s=600, validate_target=<function require_http_url>, extra_opts=None, cookies_file=False, notice="Downloaded from a user-supplied link — respect the source's copyright and terms of service; you are responsible for having the right to use it.")

Download the audio of one video link as mp3, refusing what exceeds the caps.

Order: `validate_target` on `url` (before any network); one yt-dlp
session whose every request (page, embedded page, manifest, media, fragment)
passes `validate_target` first, each redirect hop included, whose every
connection goes only to an address `validate_target` accepts, and whose
final URL after redirects passes it too; a metadata pass that refuses playlists, live streams and over-long
sources before any media bytes; the download of those same formats (no
second extraction), aborted past `max_bytes` or `timeout_s` even when
the size is unknown; a size check on the extracted file. The mp3 is written
to a fresh private directory under `download_dir` (so concurrent calls
never collide); on any failure that directory is removed.

* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A page link (YouTube, SoundCloud, Bandcamp, …).
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)) – Parent of the per-call directory holding the mp3 (the caller
    owns that directory from then on and removes it after ingest).
  * **max_bytes** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Cap on the downloaded and on the extracted file.
  * **max_duration_s** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Cap on the source’s duration. A source that reports no
    duration passes this check and is bounded by `max_bytes` and
    `timeout_s`.
  * **timeout_s** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Wall-clock budget for fetching, checked on every request and
    every received chunk (a stalled connection is bounded by yt-dlp’s
    socket timeout).
  * **validate_target** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Raises `ValueError` to refuse a URL; see
    [`require_http_url()`](#yb.download.require_http_url). Applied to every URL yt-dlp requests (each
    redirect hop before it is followed, except under the default), and
    to every address it connects to, as an IP-literal URL
    (`http://10.0.0.1:443/`; see [`yb.download.egress`](yb.download.egress.html.md#module-yb.download.egress)), so a
    validator that refuses internal addresses also stops DNS rebinding
    and redirect hops into them before they connect. With a validator
    other than the default, impersonation (curl_cffi) is not used, since
    libcurl resolves out of the check’s reach. A connection to the
    deployment’s proxy (`extra_opts["proxy"]` or the `*_PROXY`
    environment) passes: the proxy connects to the target, so the URLs are
    checked here and the address rule for proxied requests belongs there.
  * **extra_opts** ([`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Deployment yt-dlp options, restricted to
    `DEPLOYMENT_OPT_KEYS` (credentials, cookies, proxy); anything
    else raises, so no option can widen a cap or redirect the output.
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – As in [`download_youtube_video()`](#yb.download.download_youtube_video), except
    the default is `False`: a service fetching for remote users must
    not do it with the operator’s account by accident. Pass a path (or
    `None` for yb’s default file) to opt in.
  * **notice** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Copyright notice returned in the result.
* **Raises:**
  * [**ImportError**](https://docs.python.org/3/builtins/exceptions.html#ImportError) – yt-dlp is not installed (with the install command), raised
        before any network.
  * [**AudioTargetError**](#yb.download.AudioTargetError) – `validate_target` refused a URL (a `ValueError`).
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – A cap is not positive, or `extra_opts` has a key outside
        `DEPLOYMENT_OPT_KEYS`.
  * [**AudioLimitError**](#yb.download.AudioLimitError) – Playlist, live stream, too long, too large, or too slow.
  * [**AudioSourceError**](#yb.download.AudioSourceError) – yt-dlp could not get audio from the link.
  * [**RateLimitedError**](#yb.download.RateLimitedError) – The source is rate-limiting or bot-checking this
        client (a `RuntimeError`: retry later, the link may be fine).
  * [**RuntimeError**](https://docs.python.org/3/builtins/exceptions.html#RuntimeError) – This yt-dlp has no request handler the checks can hook.
* **Return type:**
  [`AudioDownload`](yb.download.bounded.html.md#yb.download.bounded.AudioDownload)

### yb.download.download_youtube_audio(url, `*`, download_dir=None, audio_format=None, bitrate=None, keep_original=False, on_error='raise', fmt='bestaudio/best', filename_template='%(title)s (%(id)s).%(ext)s', write_info_json=False, write_thumbnail=False, write_description=False, write_subtitles=False, write_auto_subtitles=False, subtitle_langs=('en',), quiet=True, extra_opts=None, start=None, end=None, precise_cuts=False, cookies_file=None, pace=None, on_subtitle_error='warn')

Download only a video’s audio (no video stream).

Simplest use: `download_youtube_audio(url)` → the best audio stream, kept
in whatever format the source offers (YouTube’s is usually Opus in a
`.webm` container), named `Title (video_id).webm` in `~/Downloads`.

Pass `audio_format` to get a specific format instead:

```pycon
>>> download_youtube_audio(url, audio_format="mp3")
```

* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The video URL (or id).
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination directory. Defaults to
    [`default_download_dir()`](#yb.download.default_download_dir).
  * **audio_format** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Target format as an extension (`"mp3"`, `".wav"`, …).
    The default `None` means **no conversion** — keep the downloaded
    bytes exactly as they came, which needs no ffmpeg and avoids
    re-encoding a lossy stream into another lossy format.
  * **bitrate** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Bitrate for lossy targets (e.g. `"320k"`). Ignored when
    `audio_format` is lossless or `None`.
  * **keep_original** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – When converting, also keep the originally downloaded
    file (by default it is removed once converted).
  * **on_error** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'raise'`, `'warn'`]) – What to do when conversion fails (ffmpeg missing or erroring).
    `"raise"` (default) propagates
    [`AudioConversionError`](yb.audio_convert.html.md#yb.audio_convert.AudioConversionError); `"warn"` emits a
    warning and returns the unconverted download. Either way the
    downloaded audio is left on disk — a failed conversion never costs
    you the download.
  * **fmt** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – yt-dlp format selector (default best audio-only stream).
  * **filename_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – yt-dlp output template (default
    `"%(title)s (%(id)s).%(ext)s"`).
  * **write_info_json** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save the full metadata as `*.info.json`.
  * **write_thumbnail** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save the thumbnail image.
  * **write_description** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save the description as `*.description`.
  * **write_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save uploaded subtitles for `subtitle_langs`.
  * **write_auto_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save auto-generated subtitles.
  * **subtitle_langs** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]) – Subtitle languages to fetch when subtitles are enabled.
  * **quiet** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Suppress yt-dlp console output.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Any additional raw yt-dlp options (merged last, so they win).
  * **pace** ([`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – As in [`download_youtube_video()`](#yb.download.download_youtube_video).
  * **on_subtitle_error** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'raise'`, `'warn'`]) – As in [`download_youtube_video()`](#yb.download.download_youtube_video).
  * **start** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – 

    Download only a span, as in
    [`download_youtube_video()`](#yb.download.download_youtube_video):
    ```pycon
    >>> download_youtube_audio(url, start="0:07.9", end="0:08.75")
    ```
  * **end** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – 

    Download only a span, as in
    [`download_youtube_video()`](#yb.download.download_youtube_video):
    ```pycon
    >>> download_youtube_audio(url, start="0:07.9", end="0:08.75")
    ```
  * **precise_cuts** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – 

    Download only a span, as in
    [`download_youtube_video()`](#yb.download.download_youtube_video):
    ```pycon
    >>> download_youtube_audio(url, start="0:07.9", end="0:08.75")
    ```
* **Return type:**
  [`DownloadResult`](yb.download.youtube.html.md#yb.download.youtube.DownloadResult)
* **Returns:**
  A [`DownloadResult`](#yb.download.DownloadResult) whose `path` is the audio file — converted
  when `audio_format` was given and conversion succeeded.
* **Raises:**
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If `on_error` is not `"raise"` or `"warn"`.
  * [**AudioConversionError**](#yb.download.AudioConversionError) – If conversion fails and `on_error="raise"`.

### yb.download.download_youtube_playlist(url, `*`, download_dir=None, playlist_items=None, skip_first=False, title_reject=None, download_archive=None, fmt='bestvideo+bestaudio/best', merge_to='mp4', filename_template='%(title)s (%(id)s).%(ext)s', write_info_json=True, write_thumbnail=False, write_description=False, write_subtitles=False, write_auto_subtitles=False, subtitle_langs=('en',), cookies_from_browser=None, extractor_args=None, quiet=True, extra_opts=None, cookies_file=None, pace=None, item_folders=False, embed_metadata=False, on_subtitle_error='warn')

Download all (or a selected subset of) a YouTube playlist’s videos.

Simplest use: `download_youtube_playlist(url)` → every video downloaded best
quality merged to mp4 into `download_dir` (default `~/Downloads`), each with
its `*.info.json` sidecar (`write_info_json` defaults to `True` here, since
a playlist download is usually an archival operation).

Selecting a subset (yt-dlp `--playlist-items` is **1-based**):

> # skip the first (“PV”/intro) entry, keep the rest
> download_youtube_playlist(url, skip_first=True)         # -> playlist_items=”2:”
> download_youtube_playlist(url, playlist_items=”2:”)     # same, explicit
> download_youtube_playlist(url, playlist_items=”2”)      # only the 2nd video
> download_youtube_playlist(url, title_reject=”PV”)       # skip entries whose title contains “PV”
* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The playlist URL.
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination directory (default [`default_download_dir()`](#yb.download.default_download_dir)).
  * **playlist_items** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – yt-dlp item selector (1-based; `"2:"`, `"2"`, `"1:5,8"`).
  * **skip_first** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Convenience for `playlist_items="2:"` (ignored if
    `playlist_items` is given).
  * **title_reject** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Skip entries whose (case-insensitive) title contains this
    substring — more robust than a positional skip if ordering changes.
  * **download_archive** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Path to a yt-dlp archive file recording downloaded ids,
    making re-runs idempotent/resumable.
  * **fmt** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – yt-dlp format selector (default best video + best audio).
  * **merge_to** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Container to merge into (default `"mp4"`; needs ffmpeg).
  * **filename_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – yt-dlp output template (default
    `"%(title)s (%(id)s).%(ext)s"`).
  * **write_info_json** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Save each video’s `*.info.json` (default `True`).
  * **write_thumbnail** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool))
  * **write_description** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool))
  * **write_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool))
  * **write_auto_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool))
* **Return type:**
  [*list*](https://docs.python.org/3/builtins/stdtypes.html#list)[[*DownloadResult*](yb.download.youtube.html.md#yb.download.youtube.DownloadResult)]

:param :
:type subtitle_langs: [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]
:param subtitle_langs: As in [`download_youtube_video()`](#yb.download.download_youtube_video).
:type cookies_from_browser: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple) | [`None`](https://docs.python.org/3/builtins/constants.html#None)
:param cookies_from_browser: Browser to read cookies from for bot-detection /

> age / region issues, e.g. `"safari"` or `("chrome", "Profile 1")`.
* **Parameters:**
  * **extractor_args** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – yt-dlp `extractor_args` (e.g.
    `{"youtube": {"player_client": ["web_safari"]}}`).
  * **quiet** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Suppress yt-dlp console output.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Any additional raw yt-dlp options (merged last, so they win).
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – As in [`download_youtube_video()`](#yb.download.download_youtube_video); an explicit
    `cookies_from_browser` takes precedence over the default file.
  * **pace** ([`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Be gentle with YouTube: a [`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) or a
    preset name (`"polite"`: sleep 20-60 s between items, 1 s between
    requests, 4 MB/s cap). Default `None` adds nothing. Raw yt-dlp
    options in `extra_opts` win over it.
  * **item_folders** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Put each item in its own folder `001_<id>/<id>.<ext>`
    (the number is the 1-based playlist position, stable under
    `playlist_items`), sidecars beside it under flat id-keyed names.
    Incompatible with a custom `filename_template`.
  * **embed_metadata** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Write title/artist/etc. into the media file (yt-dlp
    `--embed-metadata`; needs ffmpeg).
  * **on_subtitle_error** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'raise'`, `'warn'`]) – When only an item’s subtitle fetch fails (yt-dlp
    would otherwise drop the item): `"warn"` (default) warns and
    downloads that item without subtitles, in place (its result carries
    `subtitles_error`); `"raise"` stops the run at the first
    such item (no further item is fetched) and raises
    [`PlaylistSubtitleError`](#yb.download.PlaylistSubtitleError), carrying the items that did
    download before it.
* **Return type:**
  [*list*](https://docs.python.org/3/builtins/stdtypes.html#list)[[*DownloadResult*](yb.download.youtube.html.md#yb.download.youtube.DownloadResult)]

Audio only: pass `fmt="bestaudio/best", merge_to=None` (keeps the source
stream, e.g. `.m4a`, without re-encoding).

* **Raises:**
  * [**RateLimitedError**](#yb.download.RateLimitedError) – On HTTP 429 or a “confirm you’re not a bot” wall, with
        a backoff hint. (Per-item failures under `ignoreerrors` are skipped.)
  * [**PlaylistSubtitleError**](#yb.download.PlaylistSubtitleError) – Some items’ subtitles failed and
        `on_subtitle_error="raise"` (the run stops at the first such item, so
        `failures` has one entry). When a failure was a 429 / bot check it
        is the subclass [`PlaylistRateLimitedError`](#yb.download.PlaylistRateLimitedError), which is also a
        `RateLimitedError` (so `except RateLimitedError` catches it).
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`DownloadResult`](yb.download.youtube.html.md#yb.download.youtube.DownloadResult)]
* **Returns:**
  A list of [`DownloadResult`](#yb.download.DownloadResult), one per successfully-downloaded entry,
  in playlist order. Entries skipped by selection/filter or that failed
  (under `ignoreerrors`) are omitted.

### yb.download.download_youtube_subtitles(url, `*`, download_dir=None, subtitle_langs=('en',), auto_subtitles=True, filename_template='%(title)s (%(id)s).%(ext)s', quiet=True, extra_opts=None, cookies_file=None, pace=None)

Download only a video’s subtitles (no media); returns the files written.

The companion of `on_subtitle_error="warn"`: when a video came down
without its subtitles (`result.subtitles_error`), fetch them later into
the same folder, named like the video so they sit beside it:

```pycon
>>> r = download_youtube_video(url, write_subtitles=True)
>>> if r.subtitles_error:
...     download_youtube_subtitles(url, download_dir=r.path.parent)
```

* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The video URL (or id).
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination directory (default [`default_download_dir()`](#yb.download.default_download_dir)).
  * **subtitle_langs** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]) – Languages to fetch.
  * **auto_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also fetch auto-generated subtitles (default `True`).
  * **filename_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – As in [`download_youtube_video()`](#yb.download.download_youtube_video) (the subtitle
    extension is added to it).
  * **quiet** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Suppress yt-dlp console output.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Additional raw yt-dlp options (merged last).
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – See [`download_youtube_video()`](#yb.download.download_youtube_video).
  * **pace** ([`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – As in [`download_youtube_video()`](#yb.download.download_youtube_video); `"polite"` is the usual
    choice right after the captions endpoint answered 429.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]
* **Returns:**
  The subtitle files beside the video’s name (any language, `.vtt` or
  `.srt`), including ones an earlier run left there.
* **Raises:**
  [**RateLimitedError**](#yb.download.RateLimitedError) – On HTTP 429 or a “confirm you’re not a bot” wall.

### yb.download.download_youtube_video(url, `*`, download_dir=None, fmt='bestvideo+bestaudio/best', merge_to='mp4', filename_template='%(title)s (%(id)s).%(ext)s', write_info_json=False, write_thumbnail=False, write_description=False, write_subtitles=False, write_auto_subtitles=False, subtitle_langs=('en',), quiet=True, extra_opts=None, start=None, end=None, precise_cuts=False, cookies_file=None, pace=None, on_subtitle_error='warn', on_media_refused='raise')

Download a YouTube video to `download_dir` (default `~/Downloads`).

Simplest use: `download_youtube_video(url)` → best quality merged to mp4,
named `Title (video_id).mp4` in `~/Downloads`.

* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The video URL (or id).
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination directory. Defaults to
    [`default_download_dir()`](#yb.download.default_download_dir).
  * **fmt** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – yt-dlp format selector (default best video + best audio).
  * **merge_to** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Container to merge video+audio into (default `"mp4"`;
    requires ffmpeg). Set `None` to keep yt-dlp’s default.
  * **filename_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – yt-dlp output template (default
    `"%(title)s (%(id)s).%(ext)s"`).
  * **write_info_json** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save the full metadata as `*.info.json`.
  * **write_thumbnail** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save the thumbnail image.
  * **write_description** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save the description as `*.description`.
  * **write_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save uploaded subtitles for `subtitle_langs`.
  * **write_auto_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also save auto-generated subtitles.
  * **subtitle_langs** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]) – Subtitle languages to fetch when subtitles are enabled.
  * **quiet** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Suppress yt-dlp console output.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Any additional raw yt-dlp options (merged last, so they win).
  * **start** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Download only this span: seconds (`7.9`) or a timestamp
    (`"0:07.9"`, `"1:02:03"`). Either may be given alone (`end`
    only = from the beginning; `start` only = to the end). The span
    is recorded in `info["download_range"]` as `{"start", "end"}`
    seconds (`end` is `None` for “to the end”), and, with the
    default `filename_template`, in the filename (`Title (id)
    [7.9-8.75].mp4`) so a clip never collides with the full video.
    Needs ffmpeg (see [`yb.download.ranges`](yb.download.ranges.html.md#module-yb.download.ranges)).
  * **end** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Download only this span: seconds (`7.9`) or a timestamp
    (`"0:07.9"`, `"1:02:03"`). Either may be given alone (`end`
    only = from the beginning; `start` only = to the end). The span
    is recorded in `info["download_range"]` as `{"start", "end"}`
    seconds (`end` is `None` for “to the end”), and, with the
    default `filename_template`, in the filename (`Title (id)
    [7.9-8.75].mp4`) so a clip never collides with the full video.
    Needs ffmpeg (see [`yb.download.ranges`](yb.download.ranges.html.md#module-yb.download.ranges)).
  * **precise_cuts** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – With `start`/`end`, re-encode at the cuts for
    frame-accurate bounds (slower) instead of cutting at keyframes.
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Netscape-format cookies file to authenticate with (for
    headless servers where `cookies_from_browser` cannot work). Default
    `None` reads `$YB_COOKIES_FILE`, else
    `~/.config/yb/youtube-cookies.txt` if it exists, else sends no
    cookies. An explicit `cookies_from_browser` or `extra_opts`
    cookie option suppresses that default; `False` opts out of it.
    The file is checked first (`ValueError` if explicit, else a
    warning, naming only line numbers). It cannot be combined with a
    browser cookie source. yt-dlp rewrites the file with refreshed
    cookies on exit, so a file that is not writable is handed over as a
    private temporary copy instead, as is every file when
    `$YB_COOKIES_PRIVATE_COPY` is truthy (use it for parallel workers
    sharing one file); refreshed cookies are then not persisted.
  * **pace** ([`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Be gentle with YouTube: a [`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) or a
    preset name (`"polite"`: sleep 20-60 s between items, 1 s between
    requests, 4 MB/s cap). Default `None` adds nothing. Raw yt-dlp
    options in `extra_opts` win over it.
  * **on_subtitle_error** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'raise'`, `'warn'`]) – When subtitles were asked for and only their fetch
    fails (YouTube rate-limits its captions endpoint before the video
    one): `"warn"` (default) warns, processes the video again without
    subtitles (even if `extra_opts` asks for them; the formats chosen
    are kept, nothing is extracted twice), and records the reason in
    `result.subtitles_error`; `"raise"` propagates the error (a
    [`RateLimitedError`](#yb.download.RateLimitedError) for a 429, saying only the
    subtitles were refused). See [`install_subtitle_fallback()`](#yb.download.install_subtitle_fallback).
  * **on_media_refused** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'raise'`, `'subtitles'`]) – When the metadata loads but YouTube refuses the media (a 403
    on the video data, or “Requested format is not available”, see
    `MEDIA_REFUSED_MARKERS`): `"raise"` (default) propagates the
    error; `"subtitles"` fetches the subtitles for `subtitle_langs`
    (as [`download_youtube_subtitles()`](#yb.download.download_youtube_subtitles), auto-generated ones too) and
    returns a result whose `path` is `None` and whose `media_error`
    says why, so a caller that only needs the text still gets it. A block
    (429 or a bot wall) is never a refusal: it raises
    [`RateLimitedError`](#yb.download.RateLimitedError) either way.
* **Return type:**
  [`DownloadResult`](yb.download.youtube.html.md#yb.download.youtube.DownloadResult)
* **Returns:**
  A [`DownloadResult`](#yb.download.DownloadResult) with the media path (`None` after a refusal with
  `on_media_refused="subtitles"`), trimmed `info`, and any `sidecars` written.
* **Raises:**
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If `start`/`end` is not a timestamp, `end` is not
        after `start`, or `on_subtitle_error` is unknown. Raised before
        anything is fetched or written.
  * [**RateLimitedError**](#yb.download.RateLimitedError) – On HTTP 429 or a “confirm you’re not a bot” wall.

### yb.download.find_js_runtime(\*, which=<function which>, search_dirs=None)

Find Deno on `PATH`, else in its standard install location.

* **Parameters:**
  * **which** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – `PATH` lookup (injectable for tests).
  * **search_dirs** ([`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Extra directories to look in when it isn’t on `PATH`
    (default `deno_search_dirs()`).
* **Return type:**
  [`JsRuntime`](yb.download.requirements.html.md#yb.download.requirements.JsRuntime) | [`None`](https://docs.python.org/3/builtins/constants.html#None)
* **Returns:**
  The runtime found, or `None`.

### yb.download.install_subtitle_fallback(ydl, `*`, on_subtitle_error, stop_at_first=False, processed=None)

Make `ydl` survive a failed subtitle fetch; returns the failures as they happen.

Wraps `ydl.process_info` (called once per video, with the formats already
chosen), so the retry happens in place: same item, same filename and order,
no second extraction. Failures are keyed by video id (a video listed twice
in a playlist marks both rows). On a failure of the subtitle fetch only:

- `"warn"`: warn, then process the item again: first with the subtitle
  languages already written (their text handed to yt-dlp, which writes them
  again with no fetch and moves them with the video, also out of a
  `paths: {"temp": ...}` dir), then, if that fails too, with subtitles off. What `process_info` did once already for the item
  (its `"video"` pre-processors, such as `parse_metadata`, and the
  `--print`-style printings) is not done again;
- `"raise"`: re-raise (a 429 as [`RateLimitedError`](#yb.download.RateLimitedError)
  saying only the subtitles were refused). Under `ignoreerrors` yt-dlp
  then skips the item, which the recorded failure still names. With
  `stop_at_first` the run ends there instead (`_stop_exception()`,
  which the caller catches), and every item processed before it is appended
  to `processed`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SubtitleFailure`](yb.download.youtube.html.md#yb.download.youtube.SubtitleFailure)]

### yb.download.parse_timestamp(value)

Seconds from a number or a `"[[h:]m:]s[.fraction]"` string.

* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If `value` is negative, not finite, or not a timestamp.
* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### yb.download.require_http_url(url)

Default target check: an http(s) URL with a host.

This is only the floor. A service fetching on behalf of untrusted callers
should pass a `validate_target` that also refuses loopback, private,
link-local and cloud-metadata hosts.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### yb.download.search_youtube(query, `*`, limit=5, sp=None, creative_commons=False, min_s=None, max_s=None, max_age_days=None, keep=None, scan=50, extra_opts=None, cookies_file=None)

Search YouTube by name; returns up to `limit` hits, best match first.

Hand a hit’s `url` to [`download_youtube_audio()`](#yb.download.download_youtube_audio) /
[`download_youtube_video()`](#yb.download.download_youtube_video):

```pycon
>>> hits = search_youtube("हनुमान चालीसा हरिहरन", limit=6)
>>> download_youtube_audio(hits[0].url)
```

Candidates for a pipeline to screen before fetching anything, e.g. reusable
clips of a useful length:

```pycon
>>> search_youtube("house dance footwork", limit=20, creative_commons=True,
...                min_s=45, max_s=900)
```

Uses flat extraction of YouTube’s search results page (no per-video fetch),
sharing the cookie and JS-runtime handling of the downloads. Only video rows
are returned (YouTube’s channel rows are dropped); a Short’s `url` is its
`/shorts/` link. Rows are read until `limit` hits pass (`min_s`,
`max_s`, `max_age_days`, `keep`), up to `scan` rows.

* **Parameters:**
  * **query** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What to search for (any script).
  * **limit** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – How many hits to return at most, 1..:data:`MAX_SEARCH_LIMIT`.
  * **sp** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – YouTube’s own search filter, the results page’s `sp` parameter (upload
    date, duration buckets, features, … as YouTube’s filter menu encodes
    them in its links; the links’ percent-encoded form is decoded here).
    Default `VIDEOS_SP`, videos only: the search yt-dlp’s
    `ytsearchN:` makes. `""`: no filter (channel and playlist rows are
    still dropped).
  * **creative_commons** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Shorthand for `sp=CREATIVE_COMMONS_SP`: only videos
    their uploader licensed as Creative Commons. The filter is YouTube’s
    declaration; check a hit’s full info (`license`) before relying on it.
  * **min_s** ([`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Keep only hits whose duration is within these bounds
    (non-negative seconds, inclusive); a hit with no reported duration is
    dropped when either bound is set.
  * **max_s** ([`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Keep only hits whose duration is within these bounds
    (non-negative seconds, inclusive); a hit with no reported duration is
    dropped when either bound is set.
  * **max_age_days** ([`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Keep only hits uploaded at most this many days ago (inclusive,
    by `SearchHit.upload_date`, UTC). A hit with no date is dropped
    (as with `min_s` and a hit with no duration), and the flat listing
    often carries none: expect few or no hits, then screen with
    `youtube_video_info` or YouTube’s own date filter through `sp`.
  * **keep** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Keep only hits for which this returns true (after the bounds).
  * **scan** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – How many result rows to read at most, `limit`..
    `MAX_SEARCH_LIMIT`. Rows are read lazily: result pages (about 20
    rows each) are fetched only until `limit` hits pass, so with no
    filter that is about `limit` rows.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Additional raw yt-dlp options (merged last).
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – See [`download_youtube_video()`](#yb.download.download_youtube_video).
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If `query` is blank, `limit` or `scan` is out of range,
      `min_s` is above `max_s`, `max_age_days` is negative or not a
      number, or `sp` and `creative_commons` are
      both given.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit)]

### yb.download.storyboard_formats(info)

The storyboard formats in a yt-dlp info dict, largest first.

```pycon
>>> storyboard_formats({"formats": [{"format_id": "18"},
...     {"format_id": "sb1", "format_note": "storyboard", "width": 160},
...     {"format_id": "sb0", "format_note": "storyboard", "width": 320}]})
[{'format_id': 'sb0', 'format_note': 'storyboard', 'width': 320}, {'format_id': 'sb1', 'format_note': 'storyboard', 'width': 160}]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### yb.download.with_licenses(hits, `*`, matching='creative commons', on_error='skip', info_for=None, extra_opts=None, cookies_file=None)

The `hits` whose full info declares a licence matching `matching`, in order.

One `youtube_video_info` request per hit. A hit with no `license` (YouTube’s standard
licence reads as none) never matches.

* **Parameters:**
  * **hits** ([`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit)]) – Search hits ([`search_youtube()`](#yb.download.search_youtube)), or anything with a `url`.
  * **matching** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – A substring of the licence string (case-insensitive; default
    `"creative commons"`), several of them (any matches), or a function of the
    licence string returning whether to keep.
  * **on_error** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'skip'`, `'raise'`]) – What a failed fetch does: `"skip"` drops that hit (and logs a warning),
    `"raise"` lets the error out. An unverifiable hit is never kept.
  * **info_for** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – The fetch, `url -> info dict` (a seam: default [`youtube_video_info()`](#yb.download.youtube_video_info)
    with `extra_opts` and `cookies_file`).
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`LicensedHit`](yb.download.licenses.html.md#yb.download.licenses.LicensedHit)]

### yb.download.youtube_playlist_info(url, `*`, playlist_items=None, flat=True, extra_opts=None, cookies_file=None)

Fetch a playlist’s per-video metadata without downloading.

Returns a dict with playlist-level fields (`playlist_id`, `playlist_title`,
`webpage_url`, `uploader`, `count`) and an `entries` list. With
`flat=True` (default) extraction is fast/shallow (each entry has at least
`id`, `title`, `url`); with `flat=False` each entry is fully resolved
and trimmed to `_INFO_FIELDS` (slower, but includes duration/fps/etc.).

* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The playlist URL.
  * **playlist_items** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – yt-dlp `--playlist-items` selector, 1-based, e.g.
    `"2:"` (all but the first), `"2"` (only the 2nd), `"1:5,8"`.
  * **flat** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Shallow vs full per-entry extraction.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Additional raw yt-dlp options (merged last).
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – See [`download_youtube_video()`](#yb.download.download_youtube_video).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### yb.download.youtube_storyboard(url, `*`, format_id='sb0', extra_opts=None, cookies_file=None, ydl_cls=None)

Fetch a video’s storyboard (metadata plus its sprite sheets; no video).

* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The video’s URL (or anything yt-dlp resolves to one video).
  * **format_id** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Which storyboard: `sb0` (default, 320x180) down to `sb3`.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Raw yt-dlp options, as everywhere in [`yb.download`](#module-yb.download).
  * **cookies_file** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – As in [`download_youtube_video()`](#yb.download.download_youtube_video).
  * **ydl_cls** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – What to build instead of `yt_dlp.YoutubeDL` (a fake in tests).
* **Raises:**
  [**LookupError**](https://docs.python.org/3/builtins/exceptions.html#LookupError) – The video has no storyboard of that format (live streams,
      some very short videos); the message lists the ones it has.
* **Return type:**
  [`Storyboard`](yb.download.storyboards.html.md#yb.download.storyboards.Storyboard)

### yb.download.youtube_video_info(url, `*`, extra_opts=None, cookies_file=None)

Fetch a video’s metadata without downloading it.

Returns the trimmed info dict (see `_INFO_FIELDS`). Useful to preview
the title/duration/chapters before deciding to download.

`cookies_file`: see [`download_youtube_video()`](#yb.download.download_youtube_video).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### Modules

| [`bounded`](yb.download.bounded.html.md#module-yb.download.bounded)           | Link-to-audio with the safety policy applied once: [`download_audio_bounded()`](#yb.download.download_audio_bounded).   |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------|
| [`egress`](yb.download.egress.html.md#module-yb.download.egress)             | Connect-time address checks: the address a request connects to is the one checked.                                              |
| [`licenses`](yb.download.licenses.html.md#module-yb.download.licenses)         | Check the licence of search hits against their full info ([`with_licenses()`](#yb.download.with_licenses)).    |
| [`pacing`](yb.download.pacing.html.md#module-yb.download.pacing)             | Polite pacing for yt-dlp downloads, and a useful message when YouTube pushes back.                                              |
| [`probe`](yb.download.probe.html.md#module-yb.download.probe)               | Online checks for servers: do the configured cookies still get past YouTube?                                                    |
| [`ranges`](yb.download.ranges.html.md#module-yb.download.ranges)             | Download just a time range of a video: parse start/end, build yt-dlp's options.                                                 |
| [`requirements`](yb.download.requirements.html.md#module-yb.download.requirements) | Preflight for downloading: does yt-dlp have what YouTube now demands?                                                           |
| [`storyboards`](yb.download.storyboards.html.md#module-yb.download.storyboards)   | YouTube storyboards: a video's seek-bar thumbnails, by time, with no video download.                                            |
| [`warn`](yb.download.warn.html.md#module-yb.download.warn)                 | Warnings attributed to the caller's code, not to yb's own plumbing.                                                             |
| [`youtube`](yb.download.youtube.html.md#module-yb.download.youtube)           | Download YouTube videos (and their metadata) via yt-dlp.                                                                        |
