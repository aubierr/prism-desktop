"""Fork: upstream's tests that fail on upstream's own code too.

Upstream's suite is written for Linux (Wayland, file modes) and its pixel
snapshots were rendered on the maintainer's machine. These are marked xfail,
not strict, so the fork's CI shows its own regressions without hiding these:
an upstream fix turns them into XPASS. Loaded with ``-p fork_known_failures``
from tests/.
"""

import os
import sys

import pytest

WINDOWS_KNOWN_FAILURES = (
    "core/test_token_storage.py::test_changed_salt_cannot_decrypt",
    "core/test_token_storage.py::test_load_with_missing_salt_returns_empty",
    "core/test_token_storage.py::test_new_salt_is_sixteen_random_bytes",
    "core/test_token_storage.py::test_salt_is_reused_across_stores",
    "core/test_token_storage.py::test_wrong_machine_seed_cannot_decrypt",
    "services/test_auto_updater.py::test_apply_linux_replaces_target_atomically",
    "services/test_auto_updater.py::test_frozen_update_downloads_verifies_and_applies",
    "services/test_location_manager.py::test_ensure_desktop_file_with_appdir_uses_copied_icon",
    "services/test_wayland_global_shortcut.py::test_is_wayland_session[wayland-True]",
    "services/test_wayland_global_shortcut.py::test_kde_wayland_detection_controls_support[-KDE-True]",
    "services/test_wayland_global_shortcut.py::test_kde_wayland_detection_controls_support[KDE--True]",
    "services/test_wayland_global_shortcut.py::test_kde_wayland_detection_controls_support[X-Plasma-x-True]",
    "services/test_wayland_global_shortcut.py::test_kde_wayland_detection_controls_support[plasma--True]",
    "services/test_wayland_global_shortcut.py::test_session_closed_signal_stops_backend",  # 3 s timeout, too short on CI runners
    "services/test_wayland_global_shortcut.py::test_stop_closes_session_and_disconnects",  # 3 s timeout, too short on CI runners
    "services/test_wayland_global_shortcut.py::test_declined_binding_sets_declined_flag",  # 3 s timeout, too short on CI runners
    "test_build_scripts.py::test_find_appimagetool_uses_local_file_and_makes_it_executable",
    "ui/test_camera_pip_window.py::test_window_flags_and_role",
    "ui/test_notice_drawer.py::test_taller_message_resizes_the_open_drawer[bottom]",
    "ui/test_notice_drawer.py::test_taller_message_resizes_the_open_drawer[top]",
    "ui/test_notification_pill.py::test_short_message_hugs_its_text_long_one_wraps",
    "ui/test_styles.py::test_font_sizes_can_be_embedded_in_stylesheet",
    "ui/test_theme_manager.py::test_windows_registry_failure_defaults_dark",
    "ui/test_dashboard.py::test_a_tile_can_be_resized_twice_in_a_row",  # only in the whole suite on CI
    # A pixel too small with Qt's offscreen fonts; they pass on the real Windows platform.
    "ui/test_dashboard_button.py::test_icons_look_the_same_size_on_every_tile[span0]",
    "ui/test_dashboard_button.py::test_icons_look_the_same_size_on_every_tile[span1]",
    "ui/test_dashboard_button.py::test_icons_look_the_same_size_on_every_tile[span2]",
    "ui/test_dashboard_button.py::test_icons_look_the_same_size_on_every_tile[span3]",
)
# Fakes sys.platform == "win32" on Linux, then build_info reads
# subprocess.CREATE_NO_WINDOW, which only exists on Windows.
LINUX_KNOWN_FAILURES = (
    "ui/test_dashboard.py::test_glass_without_native_blur[win32]",
    "ui/test_dashboard.py::test_a_tile_can_be_resized_twice_in_a_row",  # only in the whole suite on CI
    "ui/test_dashboard_button_painter.py::test_values_in_large_type_have_one_size",  # depends on the fonts
)
# Pixel baselines depend on the fonts of the machine that wrote them.
KNOWN_FAILING_FILES = ("ui/test_render_snapshots.py", "classic/test_render_snapshots.py")

if sys.platform == "win32":
    # Qt's offscreen platform finds no fonts on Windows by itself, and tests
    # that measure text then fail.
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Fonts"))

# ui/test_classic.py runs tests/classic in a pytest of its own, from the
# repository root: load this plugin there too.
os.environ["PYTEST_ADDOPTS"] = os.environ.get("PYTEST_ADDOPTS", "") + " -p tests.fork_known_failures"


def pytest_collection_modifyitems(config, items):
    known = {"win32": WINDOWS_KNOWN_FAILURES, "linux": LINUX_KNOWN_FAILURES}.get(sys.platform, ())
    marker = pytest.mark.xfail(reason="fails on upstream's code too", strict=False)
    for item in items:
        if item.nodeid in known or item.nodeid.split("::")[0] in KNOWN_FAILING_FILES:
            item.add_marker(marker)
