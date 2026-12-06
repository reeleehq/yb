"""``on_media_refused``: the media is refused after the metadata loaded (yt-dlp faked)."""

import pytest

from yb.download import RateLimitedError, download_youtube_video

from test_download_subtitles import _FakeYDL, ydl as _ydl  # noqa: F401  (fixture and fake)

@pytest.fixture
def ydl(_ydl, monkeypatch):
    """The subtitles fake, but a metadata-only request (no ``outtmpl``) writes no file."""
    original = _FakeYDL.extract_info

    def extract_info(self, url, download=False):
        if "outtmpl" not in self.opts:
            return {"id": "abc", "title": "T"}
        return original(self, url, download=download)

    monkeypatch.setattr(_FakeYDL, "extract_info", extract_info)
    return _ydl


REFUSED_403 = "ERROR: [youtube] abc: unable to download video data: HTTP Error 403: Forbidden"
NO_FORMAT = "ERROR: [youtube] abc: Requested format is not available. Use --list-formats"


def get(tmp_path, **kw):
    return download_youtube_video("u", download_dir=tmp_path, write_subtitles=True, **kw)


def test_by_default_a_refused_media_raises_as_before(ydl, tmp_path):
    ydl.errors = [Exception(REFUSED_403)]
    with pytest.raises(Exception, match="HTTP Error 403"):
        get(tmp_path)
    assert len(ydl.seen) == 1  # nothing else was tried


@pytest.mark.parametrize("message", [REFUSED_403, NO_FORMAT])
def test_subtitles_mode_returns_the_subtitles_with_no_path_and_says_why(ydl, tmp_path, message):
    ydl.errors = [Exception(message)]
    r = get(tmp_path, on_media_refused="subtitles")
    assert r.path is None and r.media_error.endswith(message[message.index("unable") if "unable" in message else message.index("Requested"):])
    assert r.video_id == "abc" and r.info["title"] == "T"
    (vtt,) = r.sidecars["subtitles"]
    assert vtt.name.endswith(".en.vtt") and vtt.parent == tmp_path
    # the media attempt, then the subtitles-only fetch, then the metadata
    assert [bool(o.get("skip_download")) for o in ydl.seen] == [False, True, True]


def test_the_subtitles_fetch_uses_the_callers_options(ydl, tmp_path):
    ydl.errors = [Exception(REFUSED_403)]
    get(tmp_path, on_media_refused="subtitles", subtitle_langs=("fr",), extra_opts={"proxy": "p"})
    assert ydl.seen[1]["subtitleslangs"] == ["fr"] and ydl.seen[1]["proxy"] == "p"


def test_other_errors_are_not_a_refusal(ydl, tmp_path):
    ydl.errors = [Exception("ERROR: [youtube] abc: Video unavailable")]
    with pytest.raises(Exception, match="Video unavailable"):
        get(tmp_path, on_media_refused="subtitles")
    assert len(ydl.seen) == 1


def test_a_block_is_never_a_refusal(ydl, tmp_path):
    ydl.errors = [Exception("unable to download video data: HTTP Error 429: Too Many Requests")]
    with pytest.raises(RateLimitedError):
        get(tmp_path, on_media_refused="subtitles")
    assert len(ydl.seen) == 1


def test_an_unknown_mode_is_refused_before_anything_is_fetched(ydl, tmp_path):
    with pytest.raises(ValueError, match="on_media_refused"):
        get(tmp_path, on_media_refused="quietly")
    assert ydl.seen == []


def test_a_successful_download_has_no_media_error(ydl, tmp_path):
    r = get(tmp_path, on_media_refused="subtitles")
    assert r.media_error is None and r.path is not None
