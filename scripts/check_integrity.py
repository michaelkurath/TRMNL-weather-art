"""Verify the Weather Art Frame catalogue and TRMNL import ZIP."""
from collections import Counter
from itertools import product
from pathlib import Path
from zipfile import BadZipFile, ZipFile

STYLES = ("neutral", "van-gogh", "picasso", "warhol")
SCENES = {
    "village": STYLES,
    "city": STYLES,
    "mountain-lake": STYLES,
    "coastal-lighthouse": ("neutral", "van-gogh"),
}
WEATHER = (
    "clear", "overcast", "fog", "calm-rain", "windy-rain", "dry-wind",
    "snow", "thunderstorm",
)
RECIPE_REQUIRED = {
    "settings.yml", "full.liquid", "half_horizontal.liquid",
    "half_vertical.liquid", "quadrant.liquid", "shared.liquid",
}


def expected_frame_names():
    return {
        f"{scene}/{style}/{weather}{night}{portrait}.jpg"
        for scene, styles in SCENES.items()
        for style, weather, night, portrait in product(
            styles, WEATHER, ("", "-night"), ("", "-portrait")
        )
    }


def differences(expected, actual, kind):
    return [
        *(f"Missing {kind}: {name}" for name in sorted(expected - actual)),
        *(f"Unexpected {kind}: {name}" for name in sorted(actual - expected)),
    ]


def check_import_zip(archive_path, sources):
    problems = []
    try:
        with ZipFile(archive_path) as archive:
            names = Counter(archive.namelist())
            problems.extend(differences(set(sources), set(names), "ZIP entry"))
            problems.extend(
                f"Duplicate ZIP entry: {name}"
                for name, count in sorted(names.items()) if count > 1
            )
            for name in sorted(sources.keys() & names.keys()):
                if names[name] == 1 and archive.read(name) != sources[name]:
                    problems.append(f"Stale ZIP entry: {name} differs from src/{name}")
    except (BadZipFile, OSError, RuntimeError, NotImplementedError) as exc:
        problems.append(f"Cannot read import ZIP: {exc}")
    return problems


def main(root):
    frame = root / "artwork" / "frame"
    names = {
        path.relative_to(frame).as_posix()
        for path in frame.rglob("*")
        if path.is_file() and path.suffix.lower() in (".jpg", ".jpeg")
    }
    problems = differences(expected_frame_names(), names, "Frame JPEG")
    source = root / "src"
    sources = {
        path.name: path.read_bytes()
        for path in source.iterdir()
        if path.is_file() and (path.suffix == ".liquid" or path.name == "settings.yml")
    } if source.is_dir() else {}
    problems.extend(f"Missing recipe source: {name}" for name in sorted(RECIPE_REQUIRED - sources.keys()))
    problems.extend(check_import_zip(root / "dist" / "Weather_Art.zip", sources))
    if problems:
        print("\n".join(problems))
        return 1
    print(f"Verified {len(names)} Frame JPEG filenames and {len(sources)} import ZIP entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(__file__).resolve().parents[1]))
