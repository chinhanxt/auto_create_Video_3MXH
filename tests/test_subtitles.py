from auto_video_creator.subtitles import Segment, write_srt


def test_write_srt_formats_timestamp_and_skips_blank(tmp_path):
    path = tmp_path / "a.srt"
    write_srt(
        [Segment(0.0, 1.25, " Xin chào "), Segment(1.25, 2, " ")],
        path,
    )
    text = path.read_text(encoding="utf-8")
    assert "00:00:00,000 --> 00:00:01,250" in text
    assert "Xin chào" in text
    assert text.count("-->") == 1
