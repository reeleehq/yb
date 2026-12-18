# yb.download.licenses

Check the licence of search hits against their full info ([`with_licenses()`](#yb.download.licenses.with_licenses)).

YouTube’s Creative Commons search filter (`search_youtube(creative_commons=True)`) is the
uploader’s own declaration and is undocumented; Wikimedia Commons’ guidance does not trust the
filter alone. [`with_licenses()`](#yb.download.licenses.with_licenses) is the check: it fetches each hit’s full info (one request
per hit, so call it only on the hits a pipeline kept after screening, not on every search row)
and keeps those whose yt-dlp `license` field matches.

```pycon
>>> from yb.download import search_youtube, with_licenses
>>> hits = search_youtube("house dance footwork", limit=20, creative_commons=True)
>>> reusable = with_licenses(hits)
>>> [h.license for h in reusable]
['Creative Commons Attribution license (reuse allowed)']
```

The check is the declared licence string, not legal advice: attribution and the other terms of the
licence still apply to what you reuse.

```pycon
>>> from yb.download.youtube import SearchHit
>>> hit = SearchHit(id="a", title="t", duration=60, channel="c", url="https://youtu.be/a")
>>> with_licenses([hit], info_for=lambda url: {"license": "Creative Commons Attribution license (reuse allowed)"})[0].license
'Creative Commons Attribution license (reuse allowed)'
>>> with_licenses([hit], info_for=lambda url: {"license": None})
[]
```

### Module Attributes

| [`CREATIVE_COMMONS`](#yb.download.licenses.CREATIVE_COMMONS)   | the Creative Commons licence YouTube offers is "Creative Commons Attribution license (reuse allowed)".   |
|---------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| [`LicenseMatch`](#yb.download.licenses.LicenseMatch)       | any), or a function of the licence string.                                                               |

### Functions

| [`with_licenses`](#yb.download.licenses.with_licenses)(hits, \*[, matching, on_error, ...])   | The `hits` whose full info declares a licence matching `matching`, in order.   |
|-------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|

### Classes

| [`LicensedHit`](#yb.download.licenses.LicensedHit)(id, title, duration, channel, url)   | A [`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit) with the `license` its full info declares.   |
|---------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|

### yb.download.licenses.CREATIVE_COMMONS *= 'creative commons'*

the
Creative Commons licence YouTube offers is “Creative Commons Attribution license (reuse allowed)”.

* **Type:**
  What the default `matching` looks for in the `license` string (case-insensitive)

### yb.download.licenses.LicenseMatch *= str | collections.abc.Iterable[str] | collections.abc.Callable[[str], bool]*

any), or a function of the licence string.

* **Type:**
  A `matching` is a substring (or several

### *class* yb.download.licenses.LicensedHit(id, title, duration, channel, url, view_count=None, upload_date=None, license=None)

Bases: [`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit)

A [`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit) with the `license` its full info declares.

### yb.download.licenses.with_licenses(hits, `*`, matching='creative commons', on_error='skip', info_for=None, extra_opts=None, cookies_file=None)

The `hits` whose full info declares a licence matching `matching`, in order.

One `youtube_video_info` request per hit. A hit with no `license` (YouTube’s standard
licence reads as none) never matches.

* **Parameters:**
  * **hits** ([`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`SearchHit`](yb.download.youtube.html.md#yb.download.youtube.SearchHit)]) – Search hits ([`search_youtube()`](yb.download.html.md#yb.download.search_youtube)), or anything with a `url`.
  * **matching** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – A substring of the licence string (case-insensitive; default
    `"creative commons"`), several of them (any matches), or a function of the
    licence string returning whether to keep.
  * **on_error** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'skip'`, `'raise'`]) – What a failed fetch does: `"skip"` drops that hit (and logs a warning),
    `"raise"` lets the error out. An unverifiable hit is never kept.
  * **info_for** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – The fetch, `url -> info dict` (a seam: default `youtube_video_info()`
    with `extra_opts` and `cookies_file`).
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`LicensedHit`](#yb.download.licenses.LicensedHit)]
