import re
from pathlib import Path

FORBIDDEN = {"openai", "dashscope", "runninghub", "kling", "seedream"}

def test_paid_dependencies_and_workflows_are_absent(project_root):
    pyproject = (project_root / "pyproject.toml").read_text().lower()
    # Find dependencies in pyproject.toml
    deps = set(re.findall(r'\"([a-z0-9_-]+)', pyproject))
    forbidden_deps = FORBIDDEN & deps
    assert not forbidden_deps, f"Forbidden dependencies found: {forbidden_deps}"
    assert not (project_root / "workflows/runninghub").exists(), "workflows/runninghub still exists"

def test_no_forbidden_imports_in_source_code(project_root):
    src_dir = project_root / "pixelle_video"
    for path in src_dir.rglob("*.py"):
        # Ignore tests and python cache
        if "tests" in path.parts or "__pycache__" in path.parts:
            continue
        content = path.read_text(encoding="utf-8")
        # Check imports
        for line in content.splitlines():
            line_strip = line.strip()
            if line_strip.startswith("import ") or line_strip.startswith("from "):
                for word in re.findall(r'[a-zA-Z0-9_-]+', line_strip):
                    if word.lower() in FORBIDDEN:
                        raise AssertionError(f"Forbidden import '{word}' found in {path.relative_to(project_root)}: '{line_strip}'")
