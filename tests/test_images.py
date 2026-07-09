from PIL import Image

from auto_video_creator.images import AutoImageProvider, LocalImageProvider


class BrokenProvider:
    def generate(self, prompt, count, output_dir, profile):
        raise RuntimeError("quota")


def test_auto_provider_falls_back_to_local(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    Image.new("RGB", (32, 32), "blue").save(assets / "one.png")
    provider = AutoImageProvider(BrokenProvider(), LocalImageProvider(assets))
    result = provider.generate("scene", 1, tmp_path / "out", "16:9")
    assert result.source == "local"
    assert result.paths[0].exists()


def test_local_provider_repeats_assets_to_requested_count(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    Image.new("RGB", (16, 16), "red").save(assets / "one.jpg")
    result = LocalImageProvider(assets).generate("scene", 3, tmp_path / "out", "9:16")
    assert len(result.paths) == 3
