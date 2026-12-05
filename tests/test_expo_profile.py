from __future__ import annotations

import pytest

from appgraph.build import files, tech_profiles, text, verify

PROFILE = "react_native_expo"


def test_the_profile_is_known_and_has_a_style_guide():
    assert "Expo Go" in tech_profiles.get_profile(PROFILE)
    assert tech_profiles.get_verify_cmd(PROFILE).startswith("npm test")


def test_tsx_counts_as_code_and_prose_does_not():
    assert text.looks_like_code("export default function App() { return null; }", PROFILE, "App.tsx")
    assert not text.looks_like_code("Let me look at the files first.", PROFILE, "App.tsx")


def test_npm_test_needs_a_package_json(tmp_path):
    assert verify.test_command(PROFILE, tmp_path)[1]["no_tests"]
    (tmp_path / "package.json").write_text("{}")
    assert verify.test_command(PROFILE, tmp_path)[0] == ["npm", "test"]


@pytest.mark.parametrize("out, code, passed, failed, status", [
    ("Test Suites: 2 passed, 2 total\nTests:       9 passed, 9 total\n", 0, 9, 0, "passed"),
    ("Test Suites: 1 failed, 1 passed, 2 total\nTests:       3 failed, 3 total\n", 1, 0, 3, "failed"),
    ("Test Suites: 1 failed, 1 total\nTests:       0 total\n", 1, 0, 1, "failed"),
    ("No tests found, exiting with code 1\n", 1, 0, 0, "no_tests"),
])
def test_jest_output(out, code, passed, failed, status):
    result = verify.parse_test_output(out, code)
    assert (result["passed"], result["failed"], verify.test_status(result)) == (passed, failed, status)


def test_scaffold_is_seeded_into_a_redirected_output(tmp_path):
    component = tmp_path / "app/blueprint/mobile.graph.yaml"
    component.parent.mkdir(parents=True)
    component.write_text("form: {nodes: {}}\n")
    source = tmp_path / "app/mobile"
    source.mkdir()
    for name in ("package.json", "app.json", "index.ts"):
        (source / name).write_text("{}")
    files.seed_component_scaffold(component, PROFILE, tmp_path / "out")
    assert sorted(p.name for p in (tmp_path / "out/mobile").iterdir()) == ["app.json", "index.ts", "package.json"]


def test_settings_become_a_typescript_module_without_vite_files(tmp_path):
    component = tmp_path / "blueprint/mobile.graph.yaml"
    component.parent.mkdir(parents=True)
    component.write_text("form: {nodes: {}}\n")
    (component.parent / "settings.yaml").write_text("settings:\n  - key: BACKEND_FASTAPI_PORT\n    value: 8000\n")
    files.write_settings_config(component, tmp_path / "out", PROFILE)
    assert (tmp_path / "out/src/config.ts").read_text() == "export const BACKEND_FASTAPI_PORT = 8000;\n"
    assert not (tmp_path / "out/src/vite-env.d.ts").exists()
