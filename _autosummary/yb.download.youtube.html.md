# yb.download.youtube

Download YouTube videos (and their metadata) via yt-dlp.

The common case is one call — `download_youtube_video(url)` — which fetches
the best video+audio into `~/Downloads` as `Title (video_id).mp4`. Every
knob (destination, format, filename template, and which sidecar metadata to
also save) is overridable, and any raw yt-dlp option can be passed through.

The destination defaults to `$YB_DOWNLOAD_DIR` when set, else `~/Downloads`.

### Module Attributes

| [`OnConvertError`](#yb.download.youtube.OnConvertError)           | What [`download_youtube_audio()`](#yb.download.youtube.download_youtube_audio) does when a format conversion fails.                                                                                                                        |
|---------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`OnSubtitleError`](#yb.download.youtube.OnSubtitleError)          | What [`download_youtube_video()`](#yb.download.youtube.download_youtube_video) does when only the subtitles fail: `"warn"` warns and downloads the video without them (`result.subtitles_error` says why), `"raise"` propagates the error. |
| [`OnMediaRefused`](#yb.download.youtube.OnMediaRefused)           | What a refused media download does (`download_youtube_video(on_media_refused=...)`).                                                                                                                                                       |
| [`MEDIA_REFUSED_MARKERS`](#yb.download.youtube.MEDIA_REFUSED_MARKERS)    | the video data answered 403, or no format could be had.                                                                                                                                                                                    |
| [`SUBTITLE_FAILURE_MARKER`](#yb.download.youtube.SUBTITLE_FAILURE_MARKER)  | How yt-dlp's error starts when a subtitle fetch (not the video) failed.                                                                                                                                                                    |
| [`DOWNLOAD_DIR_ENV`](#yb.download.youtube.DOWNLOAD_DIR_ENV)         | Env var that overrides the default download directory.                                                                                                                                                                                     |
| [`COOKIES_FILE_ENV`](#yb.download.youtube.COOKIES_FILE_ENV)         | Env var naming a Netscape-format cookies file to authenticate downloads with.                                                                                                                                                              |
| [`COOKIES_PRIVATE_COPY_ENV`](#yb.download.youtube.COOKIES_PRIVATE_COPY_ENV) | when truthy (`1`/`true`/`yes`), each call hands yt-dlp a private temporary copy of the cookies file instead of the file itself (see `_final_opts()`).                                                                                      |
| [`DEFAULT_COOKIES_FILE`](#yb.download.youtube.DEFAULT_COOKIES_FILE)     | Cookies file used when [`COOKIES_FILE_ENV`](#yb.download.youtube.COOKIES_FILE_ENV) is unset and this file exists.                                                                                                                    |
| [`CookiesFile`](#yb.download.youtube.CookiesFile)              | a path, `None` (look for a default), or `False` (none).                                                                                                                                                                                    |
| [`DEFAULT_OUTTMPL`](#yb.download.youtube.DEFAULT_OUTTMPL)          | human title plus the stable id, e.g. "My Talk (dQw4...).mp4".                                                                                                                                                                              |
| [`ITEM_FOLDER_OUTTMPL`](#yb.download.youtube.ITEM_FOLDER_OUTTMPL)      | `001_<id>/<id>.<ext>`, sidecars beside it.                                                                                                                                                                                                 |
| [`DEFAULT_AUDIO_FMT`](#yb.download.youtube.DEFAULT_AUDIO_FMT)        | yt-dlp format selector for the best audio-only stream.                                                                                                                                                                                     |
| [`MAX_SEARCH_LIMIT`](#yb.download.youtube.MAX_SEARCH_LIMIT)         | Cap on `limit` so a typo does not turn into a thousand-result query.                                                                                                                                                                       |
| [`SEARCH_RESULTS_URL`](#yb.download.youtube.SEARCH_RESULTS_URL)       | YouTube's search results page; yt-dlp extracts it as a playlist of hits.                                                                                                                                                                   |
| [`CREATIVE_COMMONS_SP`](#yb.download.youtube.CREATIVE_COMMONS_SP)      | YouTube's `sp` search parameter restricting hits to the Creative Commons licence (the decoded value; YouTube's own links show it encoded twice).                                                                                           |
| [`VIDEOS_SP`](#yb.download.youtube.VIDEOS_SP)                | the one yt-dlp's `ytsearchN:` sends (`extractor/youtube/_search.py`), so the default search is that search.                                                                                                                                |

### Functions

| [`default_cookies_file`](#yb.download.youtube.default_cookies_file)()                            | The cookies file downloads use when none is passed, or `None`.                   |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------|
| [`default_download_dir`](#yb.download.youtube.default_download_dir)()                            | Resolve the default download directory (`$YB_DOWNLOAD_DIR` or `~/Downloads`).    |
| [`download_youtube_audio`](#yb.download.youtube.download_youtube_audio)(url, \*[, ...])            | Download only a video's audio (no video stream).                                 |
| [`download_youtube_playlist`](#yb.download.youtube.download_youtube_playlist)(url, \*[, ...])         | Download all (or a selected subset of) a YouTube playlist's videos.              |
| [`download_youtube_subtitles`](#yb.download.youtube.download_youtube_subtitles)(url, \*[, ...])        | Download only a video's subtitles (no media); returns the files written.         |
| [`download_youtube_video`](#yb.download.youtube.download_youtube_video)(url, \*[, ...])            | Download a YouTube video to `download_dir` (default `~/Downloads`).              |
| [`glob_escape`](#yb.download.youtube.glob_escape)(name)                                 | Escape glob metacharacters in a literal filename stem.                           |
| [`install_subtitle_fallback`](#yb.download.youtube.install_subtitle_fallback)(ydl, \*, ...[, ...])    | Make `ydl` survive a failed subtitle fetch; returns the failures as they happen. |
| [`resolve_output_path`](#yb.download.youtube.resolve_output_path)(info, ydl, out_dir, merge_to) | Best-effort resolution of the final media path yt-dlp produced.                  |
| [`search_youtube`](#yb.download.youtube.search_youtube)(query, \*[, limit, sp, ...])       | Search YouTube by name; returns up to `limit` hits, best match first.            |
| [`trim_info`](#yb.download.youtube.trim_info)(info)                                   | The known fields of a downloader `info` dict that are present (`{}` for none).   |
| [`youtube_dl`](#yb.download.youtube.youtube_dl)(base_opts, \*[, extra_opts, ...])      | Yield a `YoutubeDL` built the way every yb download builds one.                  |
| [`youtube_dl_cls`](#yb.download.youtube.youtube_dl_cls)()                                  | `yt_dlp.YoutubeDL`, or an `ImportError` that says how to install it.             |
| [`youtube_playlist_info`](#yb.download.youtube.youtube_playlist_info)(url, \*[, ...])             | Fetch a playlist's per-video metadata without downloading.                       |
| [`youtube_video_info`](#yb.download.youtube.youtube_video_info)(url, \*[, extra_opts, ...])    | Fetch a video's metadata without downloading it.                                 |

### Classes

| [`DownloadResult`](#yb.download.youtube.DownloadResult)(path, info[, sidecars, ...])   | Outcome of a download.                                                                                                  |
|------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------|
| [`SearchHit`](#yb.download.youtube.SearchHit)(id, title, duration, channel, url)  | One row of [`search_youtube()`](#yb.download.youtube.search_youtube) (flat extraction: no per-video fetch).     |
| [`SubtitleFailure`](#yb.download.youtube.SubtitleFailure)(video_id, error)              | An item whose subtitle fetch failed (see [`install_subtitle_fallback()`](#yb.download.youtube.install_subtitle_fallback)). |

### Exceptions

| [`PlaylistRateLimitedError`](#yb.download.youtube.PlaylistRateLimitedError)(results, failures)   | A [`PlaylistSubtitleError`](#yb.download.youtube.PlaylistSubtitleError) where YouTube refused (429 / bot check) the captions.   |
|------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| [`PlaylistSubtitleError`](#yb.download.youtube.PlaylistSubtitleError)(results, failures)      | Some playlist items' subtitles failed (`on_subtitle_error="raise"`).                                                             |

### yb.download.youtube.COOKIES_FILE_ENV *= 'YB_COOKIES_FILE'*

Env var naming a Netscape-format cookies file to authenticate downloads with.

### yb.download.youtube.COOKIES_PRIVATE_COPY_ENV *= 'YB_COOKIES_PRIVATE_COPY'*

when truthy (`1`/`true`/`yes`), each call hands yt-dlp a private
temporary copy of the cookies file instead of the file itself (see
`_final_opts()`). Set it for parallel workers sharing one file.

* **Type:**
  Env var

### yb.download.youtube.CREATIVE_COMMONS_SP *= 'EgIwAQ=='*

YouTube’s `sp` search parameter restricting hits to the Creative Commons
licence (the decoded value; YouTube’s own links show it encoded twice).
Undocumented; verified empirically (every hit’s full info carried
`license = "Creative Commons Attribution license (reuse allowed)"`).

### yb.download.youtube.CookiesFile

a path, `None` (look for a default), or `False` (none).

* **Type:**
  What `cookies_file` accepts

alias of [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[False] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### yb.download.youtube.DEFAULT_AUDIO_FMT *= 'bestaudio/best'*

yt-dlp format selector for the best audio-only stream.

### yb.download.youtube.DEFAULT_COOKIES_FILE *= '~/.config/yb/youtube-cookies.txt'*

Cookies file used when [`COOKIES_FILE_ENV`](#yb.download.youtube.COOKIES_FILE_ENV) is unset and this file exists.

### yb.download.youtube.DEFAULT_OUTTMPL *= '%(title)s (%(id)s).%(ext)s'*

human title plus the stable id, e.g. “My Talk (dQw4…).mp4”.

* **Type:**
  yt-dlp output template

### yb.download.youtube.DOWNLOAD_DIR_ENV *= 'YB_DOWNLOAD_DIR'*

Env var that overrides the default download directory.

### *class* yb.download.youtube.DownloadResult(path, info, sidecars=dict(), subtitles_error=None, media_error=None)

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
[`download_youtube_subtitles()`](#yb.download.youtube.download_youtube_subtitles).

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### media_error

Why there is no media (yt-dlp’s message), when `path` is `None`.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### *property* video_id *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The YouTube video id.

### yb.download.youtube.ITEM_FOLDER_OUTTMPL *= '%(playlist_index)03d_%(id)s/%(id)s.%(ext)s'*

`001_<id>/<id>.<ext>`, sidecars beside it.

* **Type:**
  Template for `item_folders=True`

### yb.download.youtube.MAX_SEARCH_LIMIT *= 50*

Cap on `limit` so a typo does not turn into a thousand-result query.

### yb.download.youtube.MEDIA_REFUSED_MARKERS *= ('HTTP Error 403', 'Requested format is not available')*

the
video data answered 403, or no format could be had. (yt-dlp words these
`unable to download video data: HTTP Error 403: Forbidden` and `Requested format is not
available`; not pinned against a live 403, so a refusal worded otherwise still raises.)

* **Type:**
  Phrases in yt-dlp’s error when YouTube refuses the *media* after the metadata loaded

### yb.download.youtube.OnConvertError

What [`download_youtube_audio()`](#yb.download.youtube.download_youtube_audio) does when a format conversion fails.

alias of [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[‘raise’, ‘warn’]

### yb.download.youtube.OnMediaRefused

What a refused media download does (`download_youtube_video(on_media_refused=...)`).

alias of [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[‘raise’, ‘subtitles’]

### yb.download.youtube.OnSubtitleError

What [`download_youtube_video()`](#yb.download.youtube.download_youtube_video) does when only the subtitles fail:
`"warn"` warns and downloads the video without them
(`result.subtitles_error` says why), `"raise"` propagates the error. The
same vocabulary as [`OnConvertError`](#yb.download.youtube.OnConvertError).

alias of [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[‘raise’, ‘warn’]

### *exception* yb.download.youtube.PlaylistRateLimitedError(results, failures)

Bases: [`PlaylistSubtitleError`](#yb.download.youtube.PlaylistSubtitleError), [`RateLimitedError`](yb.download.pacing.html.md#yb.download.pacing.RateLimitedError)

A [`PlaylistSubtitleError`](#yb.download.youtube.PlaylistSubtitleError) where YouTube refused (429 / bot check) the captions.

Caught by `except RateLimitedError` (back off) as well as by
`except PlaylistSubtitleError` (the partial `results` and `failures`).

### *exception* yb.download.youtube.PlaylistSubtitleError(results, failures)

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Some playlist items’ subtitles failed (`on_subtitle_error="raise"`).

#### results

The items that did download.

#### failures

The [`SubtitleFailure`](#yb.download.youtube.SubtitleFailure) of each item that did not.

### yb.download.youtube.SEARCH_RESULTS_URL *= 'https://www.youtube.com/results'*

YouTube’s search results page; yt-dlp extracts it as a playlist of hits.

### yb.download.youtube.SUBTITLE_FAILURE_MARKER *= 'Unable to download video subtitles'*

How yt-dlp’s error starts when a subtitle fetch (not the video) failed.

### *class* yb.download.youtube.SearchHit(id, title, duration, channel, url, view_count=None, upload_date=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One row of [`search_youtube()`](#yb.download.youtube.search_youtube) (flat extraction: no per-video fetch).

`duration` is in seconds and may be `None` (live streams, some results),
as may `view_count`.

`upload_date` is an ISO date (`"2026-11-13"`) when yt-dlp’s flat listing
carries `upload_date` or a `timestamp`/`release_timestamp`, else `None`.
YouTube’s results page usually shows only “3 weeks ago”, which yt-dlp does
not turn into a date, so expect `None` often; `youtube_video_info` has
the exact date.

### *class* yb.download.youtube.SubtitleFailure(video_id, error)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

An item whose subtitle fetch failed (see [`install_subtitle_fallback()`](#yb.download.youtube.install_subtitle_fallback)).

### yb.download.youtube.VIDEOS_SP *= 'EgIQAfABAQ=='*

the one yt-dlp’s `ytsearchN:`
sends (`extractor/youtube/_search.py`), so the default search is that search.

* **Type:**
  YouTube’s `sp` search parameter for videos only

### yb.download.youtube.default_cookies_file()

The cookies file downloads use when none is passed, or `None`.

`$YB_COOKIES_FILE` if set, else `~/.config/yb/youtube-cookies.txt` if it
exists. A file named by the env var that does not exist is skipped with a
warning (a typo should not silently fall back to anonymous downloads).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### yb.download.youtube.default_download_dir()

Resolve the default download directory (`$YB_DOWNLOAD_DIR` or `~/Downloads`).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### yb.download.youtube.download_youtube_audio(url, `*`, download_dir=None, audio_format=None, bitrate=None, keep_original=False, on_error='raise', fmt='bestaudio/best', filename_template='%(title)s (%(id)s).%(ext)s', write_info_json=False, write_thumbnail=False, write_description=False, write_subtitles=False, write_auto_subtitles=False, subtitle_langs=('en',), quiet=True, extra_opts=None, start=None, end=None, precise_cuts=False, cookies_file=None, pace=None, on_subtitle_error='warn')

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
    [`default_download_dir()`](#yb.download.youtube.default_download_dir).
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
  * **pace** ([`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – As in [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).
  * **on_subtitle_error** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'raise'`, `'warn'`]) – As in [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).
  * **start** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – 

    Download only a span, as in
    [`download_youtube_video()`](#yb.download.youtube.download_youtube_video):
    ```pycon
    >>> download_youtube_audio(url, start="0:07.9", end="0:08.75")
    ```
  * **end** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – 

    Download only a span, as in
    [`download_youtube_video()`](#yb.download.youtube.download_youtube_video):
    ```pycon
    >>> download_youtube_audio(url, start="0:07.9", end="0:08.75")
    ```
  * **precise_cuts** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – 

    Download only a span, as in
    [`download_youtube_video()`](#yb.download.youtube.download_youtube_video):
    ```pycon
    >>> download_youtube_audio(url, start="0:07.9", end="0:08.75")
    ```
* **Return type:**
  [`DownloadResult`](#yb.download.youtube.DownloadResult)
* **Returns:**
  A [`DownloadResult`](#yb.download.youtube.DownloadResult) whose `path` is the audio file — converted
  when `audio_format` was given and conversion succeeded.
* **Raises:**
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If `on_error` is not `"raise"` or `"warn"`.
  * [**AudioConversionError**](yb.audio_convert.html.md#yb.audio_convert.AudioConversionError) – If conversion fails and `on_error="raise"`.

### yb.download.youtube.download_youtube_playlist(url, `*`, download_dir=None, playlist_items=None, skip_first=False, title_reject=None, download_archive=None, fmt='bestvideo+bestaudio/best', merge_to='mp4', filename_template='%(title)s (%(id)s).%(ext)s', write_info_json=True, write_thumbnail=False, write_description=False, write_subtitles=False, write_auto_subtitles=False, subtitle_langs=('en',), cookies_from_browser=None, extractor_args=None, quiet=True, extra_opts=None, cookies_file=None, pace=None, item_folders=False, embed_metadata=False, on_subtitle_error='warn')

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
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination directory (default [`default_download_dir()`](#yb.download.youtube.default_download_dir)).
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
  [*list*](https://docs.python.org/3/builtins/stdtypes.html#list)[[*DownloadResult*](#yb.download.youtube.DownloadResult)]

:param :
:type subtitle_langs: [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]
:param subtitle_langs: As in [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).
:type cookies_from_browser: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple) | [`None`](https://docs.python.org/3/builtins/constants.html#None)
:param cookies_from_browser: Browser to read cookies from for bot-detection /

> age / region issues, e.g. `"safari"` or `("chrome", "Profile 1")`.
* **Parameters:**
  * **extractor_args** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – yt-dlp `extractor_args` (e.g.
    `{"youtube": {"player_client": ["web_safari"]}}`).
  * **quiet** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Suppress yt-dlp console output.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Any additional raw yt-dlp options (merged last, so they win).
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – As in [`download_youtube_video()`](#yb.download.youtube.download_youtube_video); an explicit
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
    [`PlaylistSubtitleError`](#yb.download.youtube.PlaylistSubtitleError), carrying the items that did
    download before it.
* **Return type:**
  [*list*](https://docs.python.org/3/builtins/stdtypes.html#list)[[*DownloadResult*](#yb.download.youtube.DownloadResult)]

Audio only: pass `fmt="bestaudio/best", merge_to=None` (keeps the source
stream, e.g. `.m4a`, without re-encoding).

* **Raises:**
  * [**RateLimitedError**](yb.download.html.md#yb.download.RateLimitedError) – On HTTP 429 or a “confirm you’re not a bot” wall, with
        a backoff hint. (Per-item failures under `ignoreerrors` are skipped.)
  * [**PlaylistSubtitleError**](#yb.download.youtube.PlaylistSubtitleError) – Some items’ subtitles failed and
        `on_subtitle_error="raise"` (the run stops at the first such item, so
        `failures` has one entry). When a failure was a 429 / bot check it
        is the subclass [`PlaylistRateLimitedError`](#yb.download.youtube.PlaylistRateLimitedError), which is also a
        `RateLimitedError` (so `except RateLimitedError` catches it).
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`DownloadResult`](#yb.download.youtube.DownloadResult)]
* **Returns:**
  A list of [`DownloadResult`](#yb.download.youtube.DownloadResult), one per successfully-downloaded entry,
  in playlist order. Entries skipped by selection/filter or that failed
  (under `ignoreerrors`) are omitted.

### yb.download.youtube.download_youtube_subtitles(url, `*`, download_dir=None, subtitle_langs=('en',), auto_subtitles=True, filename_template='%(title)s (%(id)s).%(ext)s', quiet=True, extra_opts=None, cookies_file=None, pace=None)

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
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination directory (default [`default_download_dir()`](#yb.download.youtube.default_download_dir)).
  * **subtitle_langs** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]) – Languages to fetch.
  * **auto_subtitles** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also fetch auto-generated subtitles (default `True`).
  * **filename_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – As in [`download_youtube_video()`](#yb.download.youtube.download_youtube_video) (the subtitle
    extension is added to it).
  * **quiet** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Suppress yt-dlp console output.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Additional raw yt-dlp options (merged last).
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – See [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).
  * **pace** ([`Pace`](yb.download.pacing.html.md#yb.download.pacing.Pace) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – As in [`download_youtube_video()`](#yb.download.youtube.download_youtube_video); `"polite"` is the usual
    choice right after the captions endpoint answered 429.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]
* **Returns:**
  The subtitle files beside the video’s name (any language, `.vtt` or
  `.srt`), including ones an earlier run left there.
* **Raises:**
  [**RateLimitedError**](yb.download.html.md#yb.download.RateLimitedError) – On HTTP 429 or a “confirm you’re not a bot” wall.

### yb.download.youtube.download_youtube_video(url, `*`, download_dir=None, fmt='bestvideo+bestaudio/best', merge_to='mp4', filename_template='%(title)s (%(id)s).%(ext)s', write_info_json=False, write_thumbnail=False, write_description=False, write_subtitles=False, write_auto_subtitles=False, subtitle_langs=('en',), quiet=True, extra_opts=None, start=None, end=None, precise_cuts=False, cookies_file=None, pace=None, on_subtitle_error='warn', on_media_refused='raise')

Download a YouTube video to `download_dir` (default `~/Downloads`).

Simplest use: `download_youtube_video(url)` → best quality merged to mp4,
named `Title (video_id).mp4` in `~/Downloads`.

* **Parameters:**
  * **url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The video URL (or id).
  * **download_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Destination directory. Defaults to
    [`default_download_dir()`](#yb.download.youtube.default_download_dir).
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
    [`RateLimitedError`](yb.download.html.md#yb.download.RateLimitedError) for a 429, saying only the
    subtitles were refused). See [`install_subtitle_fallback()`](#yb.download.youtube.install_subtitle_fallback).
  * **on_media_refused** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'raise'`, `'subtitles'`]) – When the metadata loads but YouTube refuses the media (a 403
    on the video data, or “Requested format is not available”, see
    [`MEDIA_REFUSED_MARKERS`](#yb.download.youtube.MEDIA_REFUSED_MARKERS)): `"raise"` (default) propagates the
    error; `"subtitles"` fetches the subtitles for `subtitle_langs`
    (as [`download_youtube_subtitles()`](#yb.download.youtube.download_youtube_subtitles), auto-generated ones too) and
    returns a result whose `path` is `None` and whose `media_error`
    says why, so a caller that only needs the text still gets it. A block
    (429 or a bot wall) is never a refusal: it raises
    [`RateLimitedError`](yb.download.html.md#yb.download.RateLimitedError) either way.
* **Return type:**
  [`DownloadResult`](#yb.download.youtube.DownloadResult)
* **Returns:**
  A [`DownloadResult`](#yb.download.youtube.DownloadResult) with the media path (`None` after a refusal with
  `on_media_refused="subtitles"`), trimmed `info`, and any `sidecars` written.
* **Raises:**
  * [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If `start`/`end` is not a timestamp, `end` is not
        after `start`, or `on_subtitle_error` is unknown. Raised before
        anything is fetched or written.
  * [**RateLimitedError**](yb.download.html.md#yb.download.RateLimitedError) – On HTTP 429 or a “confirm you’re not a bot” wall.

### yb.download.youtube.glob_escape(name)

Escape glob metacharacters in a literal filename stem.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### yb.download.youtube.install_subtitle_fallback(ydl, `*`, on_subtitle_error, stop_at_first=False, processed=None)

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
- `"raise"`: re-raise (a 429 as [`RateLimitedError`](yb.download.html.md#yb.download.RateLimitedError)
  saying only the subtitles were refused). Under `ignoreerrors` yt-dlp
  then skips the item, which the recorded failure still names. With
  `stop_at_first` the run ends there instead (`_stop_exception()`,
  which the caller catches), and every item processed before it is appended
  to `processed`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SubtitleFailure`](#yb.download.youtube.SubtitleFailure)]

### yb.download.youtube.resolve_output_path(info, ydl, out_dir, merge_to)

Best-effort resolution of the final media path yt-dlp produced.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### yb.download.youtube.search_youtube(query, `*`, limit=5, sp=None, creative_commons=False, min_s=None, max_s=None, max_age_days=None, keep=None, scan=50, extra_opts=None, cookies_file=None)

Search YouTube by name; returns up to `limit` hits, best match first.

Hand a hit’s `url` to [`download_youtube_audio()`](#yb.download.youtube.download_youtube_audio) /
[`download_youtube_video()`](#yb.download.youtube.download_youtube_video):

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
    Default [`VIDEOS_SP`](#yb.download.youtube.VIDEOS_SP), videos only: the search yt-dlp’s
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
  * **keep** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`SearchHit`](#yb.download.youtube.SearchHit)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Keep only hits for which this returns true (after the bounds).
  * **scan** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – How many result rows to read at most, `limit`..
    [`MAX_SEARCH_LIMIT`](#yb.download.youtube.MAX_SEARCH_LIMIT). Rows are read lazily: result pages (about 20
    rows each) are fetched only until `limit` hits pass, so with no
    filter that is about `limit` rows.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Additional raw yt-dlp options (merged last).
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – See [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If `query` is blank, `limit` or `scan` is out of range,
      `min_s` is above `max_s`, `max_age_days` is negative or not a
      number, or `sp` and `creative_commons` are
      both given.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SearchHit`](#yb.download.youtube.SearchHit)]

### yb.download.youtube.trim_info(info)

The known fields of a downloader `info` dict that are present (`{}` for none).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### yb.download.youtube.youtube_dl(base_opts, `*`, extra_opts=None, cookies_file=None, cookies_from_browser=None, ydl_cls=None, private_cookie_copy=None)

Yield a `YoutubeDL` built the way every yb download builds one.

Options merge as `base_opts`, then cookies (see `_cookie_opts()`), then
`extra_opts`, then the JS-runtime options; a cookie file yt-dlp must not
rewrite is handed over as a private copy (see `_final_opts()`).

* **Parameters:**
  * **base_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – The caller’s yt-dlp options.
  * **extra_opts** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Raw yt-dlp options merged after everything but the runtime.
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – As in [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).
  * **cookies_from_browser** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A browser cookie source the caller already put in
    `base_opts` (suppresses the default cookies file).
  * **ydl_cls** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – What to build instead of `yt_dlp.YoutubeDL` (a subclass, a
    fake in tests); default [`youtube_dl_cls()`](#yb.download.youtube.youtube_dl_cls).
  * **private_cookie_copy** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – `True` hands yt-dlp a copy of the cookies file
    so it is never rewritten (a read-only check); `None` applies the
    usual rule (see `_final_opts()`).
* **Raises:**
  [**ImportError**](https://docs.python.org/3/builtins/exceptions.html#ImportError) – yt-dlp is not installed (with the install command).

### yb.download.youtube.youtube_dl_cls()

`yt_dlp.YoutubeDL`, or an `ImportError` that says how to install it.

### yb.download.youtube.youtube_playlist_info(url, `*`, playlist_items=None, flat=True, extra_opts=None, cookies_file=None)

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
  * **cookies_file** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[[`False`](https://docs.python.org/3/builtins/constants.html#False)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – See [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### yb.download.youtube.youtube_video_info(url, `*`, extra_opts=None, cookies_file=None)

Fetch a video’s metadata without downloading it.

Returns the trimmed info dict (see `_INFO_FIELDS`). Useful to preview
the title/duration/chapters before deciding to download.

`cookies_file`: see [`download_youtube_video()`](#yb.download.youtube.download_youtube_video).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
