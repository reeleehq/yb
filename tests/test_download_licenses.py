"""``with_licenses``: recorded yt-dlp info dicts stand in for the network (no yt-dlp call is made)."""

import logging

import pytest

from yb.download import LicensedHit, SearchHit, with_licenses
from yb.download.youtube import _INFO_FIELDS, trim_info

CC = "Creative Commons Attribution license (reuse allowed)"

#: What yt-dlp's full info carries for three videos (only the fields that matter here).
INFO = {
    "https://youtu.be/cc1": {"id": "cc1", "license": CC},
    "https://youtu.be/std": {"id": "std"},  # the standard licence reads as no ``license`` field
    "https://youtu.be/cc2": {"id": "cc2", "license": CC.upper()},
    "https://youtu.be/other": {"id": "other", "license": "Some other licence"},
}


def _hit(name):
    return SearchHit(id=name, title=name.title(), duration=61.0, channel="ch",
                     url=f"https://youtu.be/{name}", view_count=7, upload_date="2026-01-02")


HITS = [_hit(n) for n in ("cc1", "std", "cc2", "other")]


def test_keeps_the_hits_whose_declared_licence_matches_in_order_with_the_licence_attached():
    got = with_licenses(HITS, info_for=INFO.__getitem__)
    assert [h.id for h in got] == ["cc1", "cc2"]  # case-insensitive; no licence and another licence dropped
    assert all(isinstance(h, LicensedHit) and h.license for h in got)
    assert got[0].license == CC and got[0].title == "Cc1" and got[0].view_count == 7
    assert got[0].url == "https://youtu.be/cc1" and got[0].upload_date == "2026-01-02"


def test_matching_is_a_substring_several_of_them_or_a_function():
    assert [h.id for h in with_licenses(HITS, matching="other", info_for=INFO.__getitem__)] == ["other"]
    assert [h.id for h in with_licenses(HITS, matching=["other", "reuse allowed"], info_for=INFO.__getitem__)] \
        == ["cc1", "cc2", "other"]
    assert [h.id for h in with_licenses(HITS, matching=lambda s: s.endswith("(reuse allowed)"),
                                        info_for=INFO.__getitem__)] == ["cc1"]
    for bad in ("", [], [""]):
        with pytest.raises(ValueError):
            with_licenses(HITS, matching=bad, info_for=INFO.__getitem__)


def test_a_failed_fetch_drops_the_hit_with_a_warning_or_raises():
    def flaky(url):
        if url.endswith("cc1"):
            raise RuntimeError("HTTP 429")
        return INFO[url]

    import yb.download.licenses as mod

    records = []
    handler = logging.Handler()
    handler.emit = records.append
    mod.logger.addHandler(handler)
    try:
        assert [h.id for h in with_licenses(HITS, info_for=flaky)] == ["cc2"]  # unverifiable is never kept
    finally:
        mod.logger.removeHandler(handler)
    assert any("cc1" in r.getMessage() and "429" in r.getMessage() for r in records)
    with pytest.raises(RuntimeError, match="429"):
        with_licenses(HITS, on_error="raise", info_for=flaky)
    with pytest.raises(ValueError):
        with_licenses(HITS, on_error="ignore", info_for=INFO.__getitem__)


def test_one_fetch_per_hit_and_none_for_no_hits():
    seen = []

    def spy(url):
        seen.append(url)
        return INFO[url]

    with_licenses(HITS, info_for=spy)
    assert seen == [h.url for h in HITS]
    assert with_licenses([], info_for=spy) == [] and len(seen) == 4


def test_the_default_fetch_is_youtube_video_info_with_the_callers_options(monkeypatch):
    calls = []
    import yb.download.licenses as mod

    monkeypatch.setattr(mod, "youtube_video_info",
                        lambda url, **kw: calls.append((url, kw)) or {"license": CC})
    got = with_licenses(HITS[:1], extra_opts={"a": 1}, cookies_file="c.txt")
    assert [h.id for h in got] == ["cc1"]
    assert calls == [("https://youtu.be/cc1", {"extra_opts": {"a": 1}, "cookies_file": "c.txt"})]


def test_the_trimmed_video_info_keeps_the_license_field():
    assert "license" in _INFO_FIELDS
    assert trim_info({"id": "x", "license": CC, "formats": ["big"]}) == {"id": "x", "license": CC}


def test_with_licenses_is_reachable_from_the_package_root():
    import yb

    assert yb.with_licenses is with_licenses
