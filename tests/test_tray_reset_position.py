"""The tray menu's "Reset window position" entry, left out where moving is off."""

import pytest
from PyQt6.QtWidgets import QApplication

from core.localization_manager import t
from ui.tray_manager import TrayManager


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def tray(app):
    manager = TrayManager(on_left_click=lambda: None, on_quit=lambda: None)
    manager.start()
    yield manager
    manager.stop()


def texts(manager):
    return [action.text() for action in manager._menu.actions()]


def test_reset_entry_is_in_the_menu_by_default(tray):
    assert texts(tray)[1] == t("tray.reset_position")


def test_reset_entry_goes_and_comes_back(tray):
    tray.set_reset_position_visible(False)
    assert t("tray.reset_position") not in texts(tray)
    assert len(tray._menu.actions()) == 3  # show, separator, quit
    tray.set_reset_position_visible(True)
    assert texts(tray)[1] == t("tray.reset_position")


def test_reset_entry_emits_its_signal(tray):
    fired = []
    tray.signals.reset_position_clicked.connect(lambda: fired.append(True))
    tray._menu.actions()[1].trigger()
    assert fired == [True]
