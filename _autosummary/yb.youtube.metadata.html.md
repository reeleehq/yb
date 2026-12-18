# yb.youtube.metadata

YouTube video metadata ↔ API snippet mapping.

Maps the platform-neutral [`yb.content.PublicationContent`](yb.content.html.md#yb.content.PublicationContent) onto a
YouTube `videos.insert` body, applying YouTube’s field limits (title <= 100
chars, description <= 5000, tags combined <= 500) and embedding the chapters
block into the description (YouTube renders chapters from description
timestamps when the first is `0:00`).

### Module Attributes

| [`CATEGORY_SCIENCE_TECH`](#yb.youtube.metadata.CATEGORY_SCIENCE_TECH)   | A useful subset of YouTube video category ids.   |
|--------------------------------------------------------------------------|--------------------------------------------------|

### Classes

| [`VideoMetadata`](#yb.youtube.metadata.VideoMetadata)(title, description[, tags, ...])   | YouTube-specific video metadata.   |
|---------------------------------------------------------------------------------------------------|------------------------------------|

### yb.youtube.metadata.CATEGORY_SCIENCE_TECH *= '28'*

A useful subset of YouTube video category ids.

### *class* yb.youtube.metadata.VideoMetadata(title, description, tags=list(), category_id='28', default_language=None, default_audio_language=None, contains_synthetic_media=None, truncate_description=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

YouTube-specific video metadata.

#### title

Title (<= 100 chars).

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### description

Description (<= 5000 chars), chapters already embedded.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### tags

Keyword tags (combined length kept under 500 chars).

* **Type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### category_id

YouTube category id (default Science & Technology).

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### default_language

BCP-47 language of the metadata text.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### default_audio_language

BCP-47 language of the audio.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### truncate_description

A description over YouTube’s 5000-character
limit raises (`False`, the default): its tail is usually the
chapters block or the licence credits, and losing either silently
breaks the chapters or the CC BY condition. `True` cuts it.

* **Type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### contains_synthetic_media

Declare that the video contains realistic
altered or synthetic content. YouTube’s disclosure rule turns on
*realism*, not on whether AI was involved: it applies when a viewer
could mistake the content for a real person, place, or event —
not to stylised artwork or a visualizer. Left unset when `None`.

* **Type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### *classmethod* from_content(content, `*`, category_id='28', with_chapters=True, contains_synthetic_media=None)

Build YouTube metadata from a platform-neutral content bundle.

Embeds the chapters block into the description (when present and
`with_chapters`), so YouTube renders interactive chapters.
`contains_synthetic_media`: see the class attribute.

* **Return type:**
  [`VideoMetadata`](#yb.youtube.metadata.VideoMetadata)

#### insert_body(`*`, privacy_status='unlisted')

Build the `videos.insert` body (snippet + status).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

#### update_snippet()

Build the snippet for `videos.update` (categoryId is required).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
