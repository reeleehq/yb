"""``download_audio_bounded``: the policy, with yt-dlp calls faked (no network)."""

import contextlib
import functools
import itertools
import http.server
import threading
import types
from pathlib import Path

import pytest

pytest.importorskip("yt_dlp")  # the pinned match_filter is built by yt-dlp

from yb.download import (  # noqa: E402
    AudioLimitError,
    AudioSourceError,
    AudioTargetError,
    COPYRIGHT_NOTICE,
    RateLimitedError,
    download_audio_bounded,
    require_http_url,
)
from yb.download import bounded  # noqa: E402
from yb.download import youtube as ytdl  # noqa: E402


@pytest.fixture
def fakes(monkeypatch, tmp_path):
    """Fake ``yt_dlp.YoutubeDL``; record its options and every request it makes."""
    seen = {
        "opts": None,
        "requests": [],
        "redirects": {},  # requested URL -> URL the response ends at
        "media_urls": ["https://cdn.example.com/a.webm"],
        "progress": [10],  # downloaded_bytes reported to the progress hooks
        "size": 10,
        "write": True,
        "preview_info": {"duration": 60},
        "downloads": 0,
        "raise": None,  # an exception the download raises, after writing a .part
    }

    class FakeYDL:
        def __init__(self, opts):
            seen["opts"] = self.params = opts

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def urlopen(self, req):
            seen["requests"].append(req)
            return types.SimpleNamespace(
                url=seen["redirects"].get(req, req), close=lambda: None
            )

        def extract_info(self, url, *, download):
            assert download is False
            self.urlopen(url)
            return dict(seen["preview_info"])

        def process_ie_result(self, info, *, download):
            seen["downloads"] += 1
            for media in seen["media_urls"]:
                self.urlopen(media)
            for hook in self.params["progress_hooks"]:
                for n in seen["progress"]:
                    hook({"downloaded_bytes": n})
            work = Path(self.params["outtmpl"]).parent
            if seen["raise"]:
                (work / "x.part").write_bytes(b"1")
                raise seen["raise"]
            if seen["write"]:
                (work / "Song (id).mp3").write_bytes(b"x" * seen["size"])
            return {
                **info,
                "id": "id",
                "title": "Song",
                "duration": 60,
                "requested_downloads": [{"filepath": str(work / "Song (id).webm")}],
            }

    monkeypatch.setattr(bounded, "youtube_dl_cls", lambda: FakeYDL)
    monkeypatch.setattr(ytdl, "with_runtime_opts", lambda opts: opts)
    return seen


def run(tmp_path, **kw):
    return download_audio_bounded("https://example.com/v", download_dir=tmp_path, **kw)


def leftovers(tmp_path):
    return sorted(p.name for p in tmp_path.iterdir())


def test_happy_path_moves_mp3_into_download_dir(fakes, tmp_path):
    got = run(tmp_path, max_bytes=100, max_duration_s=120)
    assert got.path.name == "Song (id).mp3" and got.path.exists()
    assert got.path.parent.parent == tmp_path  # its own per-call directory
    assert (got.title, got.duration_s, got.notice) == ("Song", 60, COPYRIGHT_NOTICE)
    assert [p.name for p in got.path.parent.iterdir()] == ["Song (id).mp3"]


def test_two_calls_on_one_video_do_not_collide(fakes, tmp_path):
    first, second = run(tmp_path), run(tmp_path)
    assert first.path != second.path and first.path.exists() and second.path.exists()


def test_validator_runs_before_any_network(fakes, tmp_path):
    def refuse(url):
        raise ValueError("no")

    with pytest.raises(ValueError, match="no"):
        run(tmp_path, validate_target=refuse)
    assert fakes["opts"] is None and not fakes["requests"]


def _refuse_metadata_host(url):
    if "169.254.169.254" in url:
        raise ValueError("private")


def test_every_request_is_validated_not_only_the_link(fakes, tmp_path):
    """The media URL a page points at is checked before it is fetched."""
    fakes["media_urls"] = ["http://169.254.169.254/latest/meta-data"]
    seen = []

    def validate(url):
        seen.append(url)
        _refuse_metadata_host(url)

    with pytest.raises(ValueError, match="private"):
        run(tmp_path, validate_target=validate)
    assert "http://169.254.169.254/latest/meta-data" in seen
    assert fakes["requests"] == ["https://example.com/v"]  # the media was never sent
    assert leftovers(tmp_path) == []


def test_a_redirect_into_a_refused_host_is_refused(fakes, tmp_path):
    media = fakes["media_urls"][0]
    fakes["redirects"][media] = "http://169.254.169.254/x"
    with pytest.raises(ValueError, match="private"):
        run(tmp_path, validate_target=_refuse_metadata_host)
    assert leftovers(tmp_path) == []


def test_unknown_size_stream_is_cut_at_max_bytes(fakes, tmp_path):
    fakes["progress"] = [50, 100, 101]
    with pytest.raises(AudioLimitError, match="100-byte"):
        run(tmp_path, max_bytes=100)
    assert leftovers(tmp_path) == []


def test_wall_clock_deadline_aborts(fakes, tmp_path, monkeypatch):
    ticks = itertools.chain([0.0, 0.0, 5.0], itertools.repeat(11.0))
    monkeypatch.setattr(
        bounded, "time", types.SimpleNamespace(monotonic=lambda: next(ticks))
    )
    with pytest.raises(AudioLimitError, match="time limit"):
        run(tmp_path, timeout_s=10)
    assert leftovers(tmp_path) == []


@pytest.mark.parametrize(
    "message,expected",
    [
        ("ERROR: Unsupported URL: https://example.com/v", AudioSourceError),
        ("ERROR: HTTP Error 429: Too Many Requests", RateLimitedError),
    ],
)
def test_ytdlp_errors_are_typed(fakes, tmp_path, message, expected):
    from yt_dlp.utils import DownloadError

    fakes["raise"] = DownloadError(message)
    with pytest.raises(expected):
        run(tmp_path)
    assert leftovers(tmp_path) == []


def test_source_errors_are_value_errors():
    assert issubclass(AudioSourceError, ValueError)


def test_a_refusal_is_an_audio_target_error(fakes, tmp_path):
    def refuse(url):
        raise ValueError("no")

    with pytest.raises(AudioTargetError, match="no"):
        run(tmp_path, validate_target=refuse)


def test_an_extractor_value_error_is_a_source_error_not_unwrapped(fakes, tmp_path):
    """yt-dlp records the cause of e.g. a malformed page's JSON; it is not ours."""
    import json

    from yt_dlp.utils import DownloadError

    try:
        json.loads("{")
    except ValueError as exc:
        cause = exc
    fakes["raise"] = DownloadError("bad page", exc_info=(type(cause), cause, None))
    with pytest.raises(AudioSourceError, match="bad page"):
        run(tmp_path)


def test_a_logger_is_a_deployment_option(fakes, tmp_path):
    log = object()
    run(tmp_path, extra_opts={"logger": log})
    assert fakes["opts"]["logger"] is log


def test_a_refusal_wrapped_by_ytdlp_is_unwrapped(fakes, tmp_path):
    from yt_dlp.utils import DownloadError

    refusal = AudioLimitError("download exceeds the 1-byte limit")
    fakes["raise"] = DownloadError("wrapped", exc_info=(type(refusal), refusal, None))
    with pytest.raises(AudioLimitError) as got:
        run(tmp_path)
    assert got.value is refusal


def test_no_ytdlp_is_an_import_error_with_the_hint(monkeypatch, tmp_path):
    import sys

    monkeypatch.setitem(sys.modules, "yt_dlp", None)
    with pytest.raises(ImportError, match=r"pip install 'yb\[download\]'"):
        run(tmp_path)
    assert leftovers(tmp_path) == []


def test_no_ambient_cookies_by_default(fakes, tmp_path, monkeypatch):
    jar = tmp_path / "jar.txt"
    jar.write_text("# Netscape HTTP Cookie File\n")
    monkeypatch.setenv(ytdl.COOKIES_FILE_ENV, str(jar))
    run(tmp_path / "a")
    assert "cookiefile" not in fakes["opts"]
    run(tmp_path / "b", cookies_file=jar)
    assert fakes["opts"]["cookiefile"] == str(jar)


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://h/x", "https://"])
def test_default_validator_floor(url):
    with pytest.raises(ValueError):
        require_http_url(url)


@pytest.mark.parametrize(
    "info,match",
    [
        ({"duration": 3601}, "3601s"),
        ({"_type": "playlist", "entries": [{}]}, "playlists"),
        ({"entries": [{}]}, "playlists"),
        ({"is_live": True}, "live"),
        ({"live_status": "is_upcoming"}, "live"),
    ],
)
def test_refused_from_metadata_before_downloading(fakes, tmp_path, info, match):
    fakes["preview_info"] = info
    with pytest.raises(AudioLimitError, match=match):
        run(tmp_path, max_duration_s=3600)
    assert fakes["downloads"] == 0


def test_unknown_duration_passes_the_duration_check(fakes, tmp_path):
    fakes["preview_info"] = {}
    assert run(tmp_path).path.exists()


def test_oversized_output_is_refused_and_nothing_is_left(fakes, tmp_path):
    fakes["size"] = 101
    with pytest.raises(AudioLimitError, match="100-byte"):
        run(tmp_path, max_bytes=100)
    assert leftovers(tmp_path) == []


def test_no_output_is_refused_and_nothing_is_left(fakes, tmp_path):
    fakes["write"] = False
    with pytest.raises(AudioLimitError, match="no audio"):
        run(tmp_path)
    assert leftovers(tmp_path) == []


def test_download_failure_cleans_the_work_dir(fakes, tmp_path):
    fakes["raise"] = RuntimeError("net")
    with pytest.raises(RuntimeError):
        run(tmp_path)
    assert leftovers(tmp_path) == []


def test_pinned_opts_are_single_bounded_nonlive_mp3(fakes, tmp_path):
    run(tmp_path, max_bytes=100, extra_opts={"http_headers": {"X": "1"}})
    opts = fakes["opts"]
    assert opts["max_filesize"] == 100 and opts["progress_hooks"]
    assert "rtmp" not in opts["format"] and "protocol~=" in opts["format"]
    assert opts["external_downloader_args"]["ffmpeg_i"] == [
        "-protocol_whitelist",
        "file",
    ]
    # max_downloads would make yt-dlp raise after the first success.
    assert opts["noplaylist"] and "max_downloads" not in opts
    assert opts["playlist_items"] == "1" and opts["keepvideo"] is False
    assert opts["postprocessors"][0]["preferredcodec"] == "mp3"
    # the conversion is bounded too: output bytes, CPU time, local files only
    conv = opts["postprocessor_args"]
    assert conv["extractaudio+ffmpeg_i"] == [
        "-protocol_whitelist",
        "file",
        "-format_whitelist",
        bounded.MEDIA_FORMATS,
    ]
    out = conv["extractaudio+ffmpeg_o"]
    assert (
        out[out.index("-fs") + 1] == "100"
        and int(out[out.index("-timelimit") + 1]) >= 1
    )
    assert opts["http_headers"] == {"X": "1"}  # deployment options pass through
    assert "match_filter" not in opts  # _check_preview is the one duration check
    assert opts["no_warnings"] and "m3u8'" not in opts["format"].replace(
        "m3u8_native", ""
    )


@pytest.mark.parametrize(
    "key", ["max_filesize", "outtmpl", "noplaylist", "format", "match_filter", "paths"]
)
def test_extra_opts_outside_the_allowlist_raise(fakes, tmp_path, key):
    with pytest.raises(ValueError, match=key):
        run(tmp_path, extra_opts={key: 1})
    assert fakes["opts"] is None


@pytest.mark.parametrize(
    "kw", [{"max_bytes": 0}, {"max_duration_s": -1}, {"timeout_s": 0}]
)
def test_caps_must_be_positive(fakes, tmp_path, kw):
    with pytest.raises(ValueError):
        run(tmp_path, **kw)


def test_real_ytdlp_downloads_a_local_file_as_mp3(tmp_path, monkeypatch):
    """No fakes: real yt-dlp (generic extractor) + ffmpeg against a local HTTP server."""
    import functools
    import http.server
    import shutil
    import subprocess
    import threading

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    served = tmp_path / "srv"
    served.mkdir()
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=duration=1", str(served / "a.mp3")],
        capture_output=True,
        check=True,
    )
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(served)
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        got = download_audio_bounded(
            f"http://127.0.0.1:{server.server_port}/a.mp3",
            download_dir=tmp_path / "out",
            max_bytes=10**6,
            max_duration_s=60,
        )
    finally:
        server.shutdown()
    assert got.path.suffix == ".mp3" and got.path.stat().st_size > 0


def test_a_small_source_that_decodes_to_a_huge_mp3_is_cut_at_max_bytes(tmp_path):
    """A few hundred KB of near-silent FLAC with no duration (a direct link) decodes
    to tens of MB of mp3. The conversion stops writing at ``max_bytes`` and the call
    is refused, instead of writing the whole decode to disk first."""
    import functools
    import shutil
    import subprocess
    import threading

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    served = tmp_path / "srv"
    served.mkdir()
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=8000:cl=mono",
            "-t",
            "1800",
            str(served / "quiet.flac"),
        ],
        capture_output=True,
        check=True,
    )
    assert (served / "quiet.flac").stat().st_size < 2_000_000
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(served)
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    import yb.download.bounded as bounded

    seen_sizes = []
    real_mp3_path = bounded._mp3_path

    def measuring_mp3_path(path):  # the converted file, before the size check
        found = real_mp3_path(path)
        seen_sizes.append(found.stat().st_size)
        return found

    bounded._mp3_path = measuring_mp3_path
    try:
        with pytest.raises(AudioLimitError, match="byte limit"):
            download_audio_bounded(
                f"http://127.0.0.1:{server.server_port}/quiet.flac",
                download_dir=tmp_path / "out",
                max_bytes=2_000_000,
                max_duration_s=60,  # not applied: a direct link has no duration
            )
    finally:
        bounded._mp3_path = real_mp3_path
        server.shutdown()
    # 30 minutes of mp3 is ~43 MB; nothing written may be far past the cap
    assert seen_sizes and max(seen_sizes) < 3_000_000, seen_sizes


#: Playlists, by path.
_PLAYLISTS = {
    "/hls.mp3": b"ID3\x04\x00\x00\x00\x00\x00\x00#EXTM3U\n#EXTINF:2,\na.mp3\n",
    "/concat.mp3": b"ffconcat version 1.0\nfile a.mp3\n",
    "/dash.mp3": b'<MPD profiles="urn:mpeg:DASH:profile:full:2011"/>',
}


class _Hostile(http.server.BaseHTTPRequestHandler):
    """A page embedding a loopback media URL, a redirect into it, endless streams."""

    protocol_version = "HTTP/1.1"
    port = 0

    def log_message(self, *args):
        pass

    def _send(self, body: bytes, ctype: str):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        secret = f"http://127.0.0.1:{self.port}/secret.mp3"
        if self.path == "/page.html":
            self._send(
                f'<html><audio src="{secret}"></audio></html>'.encode(), "text/html"
            )
        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", secret)
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path in ("/endless.mp3", "/slow.mp3"):
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            chunk = b"\xff" * 4096
            try:
                while True:
                    self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                    self.wfile.flush()
                    if self.path == "/slow.mp3":
                        threading.Event().wait(0.1)
            except OSError:
                pass  # the client hung up, as it should
        elif self.path in _PLAYLISTS:
            self._send(_PLAYLISTS[self.path], "audio/mpeg")
        elif self.path == "/secret.mp3":
            self._send(b"\xff" * 100, "audio/mpeg")
        else:
            self._send(b"<html>nothing to see</html>", "text/html")


@pytest.fixture
def hostile():
    """Base URL of a :class:`_Hostile` server, reached as ``localhost``."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Hostile)
    _Hostile.port = server.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://localhost:{server.server_port}"
    server.shutdown()


def _no_ip_literal_loopback(url):
    from urllib.parse import urlparse

    if urlparse(url).hostname == "127.0.0.1":
        raise ValueError(f"refused {url}")


@pytest.mark.parametrize("path", ["/page.html", "/redirect"])
def test_real_ytdlp_never_hands_back_a_refused_host(hostile, tmp_path, path):
    with pytest.raises(ValueError, match="refused http://127.0.0.1"):
        download_audio_bounded(
            hostile + path,
            download_dir=tmp_path,
            validate_target=_no_ip_literal_loopback,
        )
    assert leftovers(tmp_path) == []


def test_real_ytdlp_cuts_an_endless_stream_at_max_bytes(hostile, tmp_path):
    with pytest.raises(AudioLimitError, match="100000-byte"):
        download_audio_bounded(
            hostile + "/endless.mp3", download_dir=tmp_path, max_bytes=100_000
        )
    assert leftovers(tmp_path) == []


def test_real_ytdlp_stops_a_trickle_at_the_deadline(hostile, tmp_path):
    with pytest.raises(AudioLimitError, match="time limit"):
        download_audio_bounded(
            hostile + "/slow.mp3", download_dir=tmp_path, timeout_s=0.5
        )
    assert leftovers(tmp_path) == []


@pytest.mark.parametrize("path", sorted(_PLAYLISTS))
def test_real_ytdlp_takes_a_recording_not_a_playlist(hostile, tmp_path, path):
    with pytest.raises(AudioSourceError, match="is a playlist"):
        download_audio_bounded(hostile + path, download_dir=tmp_path)
    assert leftovers(tmp_path) == []


def test_the_conversion_opens_recordings_only(tmp_path):
    import shutil
    import subprocess

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    tone = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1"]
    subprocess.run([*tone, str(tmp_path / "a.mp3")], check=True)
    (tmp_path / "list.m3u8").write_text(
        "#EXTM3U\n#EXT-X-TARGETDURATION:2\n#EXTINF:1,\na.mp3\n#EXT-X-ENDLIST\n"
    )
    args = bounded._conversion_args(10**6, deadline=0.0)["extractaudio+ffmpeg_i"]

    def opens(name):
        cmd = ["ffmpeg", "-v", "error", *args, "-i", str(tmp_path / name)]
        out = str(tmp_path / f"{name}.wav")
        return subprocess.run([*cmd, out], capture_output=True).returncode == 0

    assert opens("a.mp3") and not opens("list.m3u8")


def test_real_ytdlp_unsupported_page_is_an_audio_source_error(hostile, tmp_path):
    with pytest.raises(AudioSourceError, match="Unsupported URL"):
        download_audio_bounded(hostile + "/nothing", download_dir=tmp_path)
    assert leftovers(tmp_path) == []


def test_ffmpeg_fallback_may_only_read_local_files():
    """HLS delegated to ffmpeg must not fetch segments behind the request guard."""
    from yt_dlp import YoutubeDL
    from yt_dlp.downloader.external import FFmpegFD

    opts = bounded._pinned_opts(Path("w"), max_bytes=1, deadline=0.0)
    ydl = YoutubeDL({"external_downloader_args": opts["external_downloader_args"]})
    fd = FFmpegFD(ydl, ydl.params)
    assert fd._configuration_args(("_i1", "_i")) == ["-protocol_whitelist", "file"]


def test_real_ytdlp_bounds_a_fragmented_hls_source(tmp_path):
    """HLS (native, fragment by fragment): every fragment URL is checked, the byte
    cap holds across fragments, and a source under the caps comes out as mp3."""
    import shutil
    import subprocess

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    served = tmp_path / "srv"
    served.mkdir()
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=6",
            "-c:a",
            "aac",
            "-f",
            "hls",
            "-hls_time",
            "1",
            "-hls_list_size",
            "0",
            "-hls_segment_filename",
            str(served / "seg%03d.ts"),
            str(served / "a.m3u8"),
        ],
        capture_output=True,
        check=True,
    )
    segments = sorted(served.glob("seg*.ts"))
    total = sum(p.stat().st_size for p in segments)
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(served)
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/a.m3u8"
    seen = []
    try:
        with pytest.raises(AudioLimitError, match="byte limit"):
            download_audio_bounded(
                url, download_dir=tmp_path / "capped", max_bytes=total // 3
            )
        assert leftovers(tmp_path / "capped") == []
        got = download_audio_bounded(
            url, download_dir=tmp_path / "ok", validate_target=seen.append
        )
    finally:
        server.shutdown()
    assert got.path.suffix == ".mp3" and got.path.stat().st_size > 0
    assert {p.name for p in segments} <= {u.rsplit("/", 1)[-1] for u in seen}


def test_pinned_opts_keep_signed_url_file_names_short():
    """Regression (#77): a long id from a signed, redirected URL must not overflow the name."""
    yt_dlp = pytest.importorskip("yt_dlp")
    opts = bounded._pinned_opts(Path("w"), max_bytes=1, deadline=0.0)
    name = yt_dlp.YoutubeDL(opts).prepare_filename(
        {"title": "t" * 300, "id": "52892780?" + "s" * 350, "ext": "mp3"}
    )
    assert len(Path(name).name) + len(".part") < 255


# --- connect-time address checks: DNS rebinding and redirect hops ------------


class _Recorder(http.server.BaseHTTPRequestHandler):
    """Serves a little mp3-ish body and records every path it is asked for."""

    hits: list = []
    redirect_to = ""

    def log_message(self, *args):
        pass

    def do_GET(self):
        type(self).hits.append(self.path)
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", type(self).redirect_to)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = b"\xff" * 100
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _serve(handler_cls):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.fixture
def fake_dns(monkeypatch):
    """A resolver under the connect-time check: ``rebind.test`` answers loopback.

    It stands for the second answer of a rebinding name: the URL check's own
    lookup (in the validators below) saw a public address, the connection's
    lookup sees an internal one.
    """
    import socket

    from yb.download import egress

    real = egress._STDLIB_GETADDRINFO

    def resolve(host, port, *args, **kwargs):
        if host == "rebind.test":
            host = "127.0.0.1"
        return real(host, port, *args, **kwargs)

    # the system resolver itself: the check installs over it, as over any other
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    monkeypatch.setattr(egress, "_resolve", egress._resolve)  # restored after
    monkeypatch.delenv("http_proxy", raising=False)
    monkeypatch.delenv("HTTP_PROXY", raising=False)
    monkeypatch.setenv("NO_PROXY", "*")


def _refuse_loopback_literals(url):
    """A URL check whose DNS (not consulted here) said every name is public."""
    from urllib.parse import urlparse

    if urlparse(url).hostname.startswith("127."):
        raise ValueError(f"refused {url}")


def test_a_rebinding_name_never_connects_to_the_internal_address(fake_dns, tmp_path):
    """The name passes the URL check, then resolves to loopback to connect: refused."""

    class Hits(_Recorder):
        hits = []

    server = _serve(Hits)
    try:
        with pytest.raises(
            AudioTargetError, match="refused to connect to http://127.0.0.1"
        ):
            download_audio_bounded(
                f"http://rebind.test:{server.server_port}/secret.mp3",
                download_dir=tmp_path,
                validate_target=_refuse_loopback_literals,
            )
    finally:
        server.shutdown()
    assert Hits.hits == []  # not even a request reached the internal server
    assert leftovers(tmp_path) == []


def test_an_intermediate_redirect_hop_is_never_requested(fake_dns, tmp_path):
    """A 302 into a refused address: the hop is refused before it connects (no blind GET)."""

    class Public(_Recorder):
        hits = []

    class Internal(_Recorder):
        hits = []

    internal = _serve(Internal)
    Public.redirect_to = f"http://127.0.0.1:{internal.server_port}/admin"
    public = _serve(Public)

    def refuse_internal_port(url):
        from urllib.parse import urlparse

        if urlparse(url).port == internal.server_port:
            raise ValueError(f"refused {url}")

    try:
        with pytest.raises(AudioTargetError, match="refused to connect"):
            download_audio_bounded(
                f"http://127.0.0.1:{public.server_port}/redirect",
                download_dir=tmp_path,
                validate_target=refuse_internal_port,
            )
    finally:
        public.shutdown()
        internal.shutdown()
    assert Public.hits == ["/redirect"] and Internal.hits == []  # asked once, no retry
    assert leftovers(tmp_path) == []


@pytest.fixture
def redirecting(fake_dns):
    """``(start url, hop requests, set_hop)``: a page that redirects through a hop, which
    redirects back to a recording on the page's own server."""

    class Public(_Recorder):
        hits = []

    class Hop(_Recorder):
        hits = []

        def do_GET(self):
            self.path = "/redirect"  # whatever it is asked, it redirects
            super().do_GET()

    hop, public = _serve(Hop), _serve(Public)
    Hop.redirect_to = f"http://127.0.0.1:{public.server_port}/a.mp3"

    def set_hop(host):
        Public.redirect_to = f"http://{host}:{hop.server_port}/token"

    yield f"http://127.0.0.1:{public.server_port}/redirect", Hop.hits, set_hop
    public.shutdown()
    hop.shutdown()


def _only_handler(monkeypatch, key):
    """Leave yt-dlp the one request handler ``key`` (its fallbacks stay out of the way)."""
    pytest.importorskip("requests")
    monkeypatch.setattr(bounded, "CHECKED_REQUEST_HANDLERS", frozenset({key}))


def _refuse_rebind_test(url):
    """A rule about names: an allow list, say, or ``metadata.internal``."""
    from urllib.parse import urlparse

    if urlparse(url).hostname == "rebind.test":
        raise ValueError(f"not an allowed host: {url}")


@pytest.mark.parametrize("handler", ["Urllib", "Requests"])
def test_a_hop_refused_by_name_is_never_requested(
    redirecting, monkeypatch, tmp_path, handler
):
    """The chain ends on an allowed host and the hop's address is fine: only the hop's
    URL says it is refused."""
    _only_handler(monkeypatch, handler)
    start, hop_hits, set_hop = redirecting
    set_hop("rebind.test")
    with pytest.raises(AudioTargetError, match="not an allowed host"):
        download_audio_bounded(
            start, download_dir=tmp_path, validate_target=_refuse_rebind_test
        )
    assert hop_hits == [] and leftovers(tmp_path) == []


@pytest.mark.parametrize("handler", ["Urllib", "Requests"])
@pytest.mark.parametrize(
    "host", ["%72ebind.test", "rebind%2etest", "u:p@rebind%2Etest"]
)
def test_an_encoded_host_does_not_hide_a_refused_name(
    redirecting, monkeypatch, tmp_path, handler, host
):
    """urllib decodes the host after the check: ``%72ebind.test`` is ``rebind.test``."""
    _only_handler(monkeypatch, handler)
    start, hop_hits, set_hop = redirecting
    set_hop(host)
    port = start.rsplit(":", 1)[1].split("/")[0]
    for link in (start, f"http://{host}:{port}/token"):  # as a hop, and as the link
        with pytest.raises(
            AudioTargetError, match="percent-encoded|not an allowed host"
        ):
            download_audio_bounded(
                link, download_dir=tmp_path, validate_target=_refuse_rebind_test
            )
    assert hop_hits == [] and leftovers(tmp_path) == []


def test_a_malformed_first_location_does_not_open_a_second_way(fake_dns, tmp_path):
    """requests fails on it, so yt-dlp starts the chain again on urllib."""

    class Hop(_Recorder):
        hits = []

    hop = _serve(Hop)

    class Public(_Recorder):
        hits = []

        def do_GET(self):
            first = not type(self).hits
            encoded = f"http://%72ebind.test:{hop.server_port}/token"
            type(self).redirect_to = "http://[::1/x" if first else encoded
            super().do_GET()

    public = _serve(Public)
    try:
        with pytest.raises((AudioTargetError, AudioSourceError)):
            download_audio_bounded(
                f"http://127.0.0.1:{public.server_port}/redirect",
                download_dir=tmp_path,
                validate_target=_refuse_rebind_test,
            )
    finally:
        public.shutdown()
        hop.shutdown()
    assert Public.hits and Hop.hits == []


def test_a_refused_hop_does_not_show_the_servers_url(redirecting, tmp_path):
    start, _, set_hop = redirecting
    set_hop("user:secret@rebind.test")

    def refuse(url):
        if "rebind.test" in url:
            raise ValueError("not an allowed host")

    with pytest.raises(AudioTargetError, match="not an allowed host") as refused:
        download_audio_bounded(start, download_dir=tmp_path, validate_target=refuse)
    assert "secret" not in str(refused.value) and "/token" not in str(refused.value)


@pytest.mark.parametrize("handler", ["Urllib", "Requests"])
def test_a_redirect_chain_stops_at_the_deadline(
    fake_dns, monkeypatch, tmp_path, handler
):
    _only_handler(monkeypatch, handler)

    class Slow(_Recorder):
        hits = []

        def do_GET(self):
            threading.Event().wait(0.3)
            type(self).redirect_to = f"/redirect?{len(type(self).hits)}"
            self.path = "/redirect"
            super().do_GET()

    server = _serve(Slow)
    try:
        with pytest.raises(AudioLimitError, match="time limit"):
            download_audio_bounded(
                f"http://127.0.0.1:{server.server_port}/redirect",
                download_dir=tmp_path,
                validate_target=lambda url: None,
                timeout_s=0.5,
            )
    finally:
        server.shutdown()
    assert len(Slow.hits) < 5


def test_a_yt_dlp_without_request_handlers_is_an_error():
    from yt_dlp import YoutubeDL

    with YoutubeDL({"quiet": True}) as ydl:
        director = ydl._request_director
        ydl._request_director = None
        try:
            with pytest.raises(RuntimeError, match="no request handlers"):
                bounded._keep_checked_handlers(ydl)
            with pytest.raises(RuntimeError, match="no request handlers"):
                bounded._check_redirects(ydl, _refuse_rebind_test, 0.0)
        finally:
            ydl._request_director = director
    bounded._keep_checked_handlers(object())  # a stand-in has nothing to check


@pytest.mark.parametrize("handler", ["Urllib", "Requests"])
def test_an_allowed_hop_is_followed(redirecting, monkeypatch, tmp_path, handler):
    _only_handler(monkeypatch, handler)
    start, hop_hits, set_hop = redirecting
    set_hop("localhost")
    seen = []
    with pytest.raises(AudioSourceError):  # the served body is no real recording
        download_audio_bounded(
            start, download_dir=tmp_path, validate_target=seen.append
        )
    assert hop_hits
    assert any("localhost" in url and url.endswith("/token") for url in seen)


@pytest.mark.parametrize("handler", ["Urllib", "Requests"])
def test_a_hop_through_a_proxy_is_checked(fake_dns, monkeypatch, tmp_path, handler):
    """The proxy looks names up, so the address check sees the proxy only."""
    _only_handler(monkeypatch, handler)
    monkeypatch.delenv("NO_PROXY", raising=False)

    class Proxy(_Recorder):
        hits = []

        def do_GET(self):  # an absolute URL: the request line of a proxied request
            type(self).hits.append(self.path)
            self.send_response(302)
            self.send_header("Location", "http://rebind.test/token")
            self.send_header("Content-Length", "0")
            self.end_headers()

    proxy = _serve(Proxy)
    try:
        with pytest.raises(AudioTargetError, match="not an allowed host"):
            download_audio_bounded(
                "http://public.test/a",
                download_dir=tmp_path,
                validate_target=_refuse_rebind_test,
                extra_opts={"proxy": f"http://127.0.0.1:{proxy.server_port}"},
            )
    finally:
        proxy.shutdown()
    assert Proxy.hits == ["http://public.test/a"]


@pytest.mark.parametrize("handler", ["Urllib", "Requests"])
def test_a_hops_credentials_cannot_write_the_proxys_request(
    fake_dns, monkeypatch, tmp_path, handler
):
    """urllib decodes the whole host part, credentials included, into ``CONNECT``."""
    _only_handler(monkeypatch, handler)
    monkeypatch.delenv("NO_PROXY", raising=False)

    class Proxy(_Recorder):
        hits = []

        def do_GET(self):
            type(self).hits.append(self.raw_requestline)
            self.send_response(302)
            injected = "rebind.test%3A443%20HTTP%2F1.1%0D%0A%20x"
            self.send_header("Location", f"https://{injected}@ok.test:443/x")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_CONNECT(self):
            type(self).hits.append(self.raw_requestline)
            self.send_error(502)

    proxy = _serve(Proxy)
    try:
        with pytest.raises((AudioTargetError, AudioSourceError)) as refused:
            download_audio_bounded(
                "http://public.test/a",
                download_dir=tmp_path,
                validate_target=_refuse_rebind_test,
                extra_opts={"proxy": f"http://127.0.0.1:{proxy.server_port}"},
            )
    finally:
        proxy.shutdown()
    assert not any(b"rebind.test" in line for line in Proxy.hits)
    if handler == "Urllib":
        assert len(Proxy.hits) == 1
        assert type(refused.value) is AudioTargetError
        assert "may not carry credentials" in str(refused.value)


@pytest.mark.parametrize("handler", ["Urllib", "Requests"])
def test_a_hop_whose_name_rebinds_is_refused_at_its_address(
    redirecting, monkeypatch, tmp_path, handler
):
    """The URL check passes the hop's name; the connection's lookup says loopback."""
    _only_handler(monkeypatch, handler)
    start, hop_hits, set_hop = redirecting
    set_hop("rebind.test")
    hop_port = []

    def refuse_the_hops_address(url):
        from urllib.parse import urlparse

        parts = urlparse(url)
        if parts.hostname == "rebind.test":
            hop_port.append(parts.port)
        elif parts.port in hop_port:
            raise ValueError(f"refused {url}")

    with pytest.raises(
        AudioTargetError, match="refused to connect to http://127.0.0.1"
    ):
        download_audio_bounded(
            start, download_dir=tmp_path, validate_target=refuse_the_hops_address
        )
    assert hop_port and hop_hits == []


def test_a_validator_bug_refuses_the_hop(redirecting, tmp_path):
    start, hop_hits, set_hop = redirecting
    set_hop("rebind.test")

    def buggy(url):
        if "rebind" in url:
            raise KeyError(url)

    with pytest.raises(AudioTargetError, match="refused to connect"):
        download_audio_bounded(start, download_dir=tmp_path, validate_target=buggy)
    assert hop_hits == []


def test_impersonation_cannot_route_around_the_check(fake_dns, tmp_path):
    """curl_cffi resolves and follows redirects in C: it is not used under a validator."""
    pytest.importorskip("curl_cffi")

    class Public(_Recorder):
        hits = []

    class Internal(_Recorder):
        hits = []

    internal = _serve(Internal)
    Public.redirect_to = f"http://127.0.0.1:{internal.server_port}/admin"
    public = _serve(Public)

    def refuse_internal_port(url):
        from urllib.parse import urlparse

        if urlparse(url).port == internal.server_port:
            raise ValueError(f"refused {url}")

    try:
        with pytest.raises(ValueError):
            download_audio_bounded(
                f"http://127.0.0.1:{public.server_port}/redirect",
                download_dir=tmp_path,
                validate_target=refuse_internal_port,
                extra_opts={"extractor_args": {"generic": {"impersonate": ["chrome"]}}},
            )
    finally:
        public.shutdown()
        internal.shutdown()
    assert Internal.hits == []
    assert leftovers(tmp_path) == []


def test_only_handlers_that_resolve_in_python_are_kept():
    from yt_dlp import YoutubeDL

    with YoutubeDL({"quiet": True}) as ydl:
        bounded._keep_checked_handlers(ydl)
        kept = set(ydl._request_director.handlers)
    assert kept and kept <= bounded.CHECKED_REQUEST_HANDLERS


def test_a_validator_that_resolves_names_does_not_recurse(fake_dns, tmp_path):
    """The usual shape: resolve the host (an IP literal too), refuse internal addresses."""
    import ipaddress
    import socket
    from urllib.parse import urlparse

    class Hits(_Recorder):
        hits = []

    server = _serve(Hits)

    def resolving(url):
        for info in socket.getaddrinfo(urlparse(url).hostname, None):
            if ipaddress.ip_address(info[4][0]).is_loopback:
                raise ValueError(f"refused {url}")

    try:
        with pytest.raises(AudioTargetError, match="refused"):
            download_audio_bounded(
                f"http://rebind.test:{server.server_port}/a.mp3",
                download_dir=tmp_path,
                validate_target=resolving,
            )
    finally:
        server.shutdown()
    assert Hits.hits == []


def test_a_validator_bug_refuses_the_connection():
    check = bounded._address_rule(lambda url: 1 / 0)
    with pytest.raises(bounded.AddressRefusedError, match="division"):
        check("93.184.216.34", 443)


def test_a_lookup_without_a_port_is_not_a_connection():
    """socks4/5 resolve the target with no port (for the proxy); a URL check resolves
    with none too. Neither is refused as a connection."""
    check = bounded._address_rule(_refuse_loopback_literals)
    for port in (None, 0):
        check("127.0.0.1", port)


def test_a_validator_resolving_with_no_port_accepts_named_hosts(fake_dns, tmp_path):
    """The usual validator shape (reelee's): ``getaddrinfo(host, None)`` on the name.

    Its own lookups run with the check suspended; the connection is still checked."""
    import ipaddress
    import socket
    from urllib.parse import urlparse

    class Hits(_Recorder):
        hits = []

    server = _serve(Hits)
    port = server.server_port
    looked_up = []

    def resolving_public_names(url):
        host = urlparse(url).hostname
        infos = socket.getaddrinfo(host, None)
        looked_up.append(host)
        if host != "rebind.test" and any(
            ipaddress.ip_address(i[4][0]).is_loopback for i in infos
        ):
            raise ValueError(f"refused {url}")

    try:
        with pytest.raises(
            AudioTargetError, match=f"refused to connect to http://127.0.0.1:{port}"
        ):
            download_audio_bounded(
                f"http://rebind.test:{port}/a.mp3",
                download_dir=tmp_path,
                validate_target=resolving_public_names,
            )
    finally:
        server.shutdown()
    assert "rebind.test" in looked_up  # the URL check ran (and passed) on the name
    assert Hits.hits == []


def test_an_address_refusal_is_a_connection_error_and_a_target_error():
    assert issubclass(bounded.AddressRefusedError, OSError)
    assert issubclass(bounded.AddressRefusedError, AudioTargetError)


def test_the_default_floor_skips_the_address_check(monkeypatch):
    calls = []
    monkeypatch.setattr(bounded, "address_check", lambda check: calls.append(check))
    with bounded._connect_guard(require_http_url, types.SimpleNamespace(proxies={})):
        pass
    assert calls == []


def test_only_the_proxy_itself_is_trusted():
    """A proxy's address passes; a no_proxy list and the noproxy marker are not proxies."""
    ydl = types.SimpleNamespace(
        proxies={"https": "http://127.0.0.1:3128", "no": "*", "http": "__noproxy__"}
    )
    trusted = bounded._proxy_endpoints(ydl)
    assert trusted == {("127.0.0.1", 3128)}
    check = bounded._address_rule(_refuse_loopback_literals, trusted=trusted)
    check("127.0.0.1", 3128)  # the proxy
    with pytest.raises(bounded.AddressRefusedError):
        check("127.0.0.1", 80)  # a direct connection around it
    assert bounded._proxy_endpoints(types.SimpleNamespace(proxies={"no": "*"})) == set()


def test_fragments_stay_on_the_checked_thread(fakes, tmp_path):
    """No worker threads (they would not see the check): one fragment at a time, and
    no merged formats (yt-dlp downloads the parts of a merge in a thread pool)."""
    run(tmp_path)
    assert fakes["opts"]["concurrent_fragment_downloads"] == 1
    assert "+" not in fakes["opts"]["format"]


def test_a_resolver_installed_over_ours_is_wrapped_not_lost(monkeypatch):
    """gevent-style replacement of socket.getaddrinfo: the next check reinstalls over it."""
    import socket

    from yb.download import egress

    calls = []

    def other(host, port, *args, **kwargs):
        calls.append(host)
        return egress._STDLIB_GETADDRINFO(host, port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", other)
    monkeypatch.setattr(egress, "_resolve", egress._resolve)
    seen = []
    with egress.address_check(lambda ip, port: seen.append(ip)):
        socket.getaddrinfo("127.0.0.1", 80, 0, socket.SOCK_STREAM)
    assert calls == ["127.0.0.1"] and seen == ["127.0.0.1"]
