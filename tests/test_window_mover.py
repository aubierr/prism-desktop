"""Moving the window while a notice is out (fork feature on upstream's notice drawer)."""

import pytest
from PyQt6.QtCore import QPoint
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from ui import window_placement


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def dashboard(app):
    from ui.dashboard import Dashboard

    dash = Dashboard({"appearance": {"tray_position": "bottom", window_placement.ENABLED_KEY: True}})
    dash.show()
    QTest.qWait(700)
    dash.refresh_tray_anchor(move_now=True)
    dash.notice_center.dashboard_shown()
    yield dash
    dash.hide()
    app.removeEventFilter(dash)
    dash.deleteLater()


def open_drawer(dash):
    dash.show_toast("hello")
    QTest.qWait(1200)
    assert dash.notice_center.drawer_h > 0


def manual_move(dash, monkeypatch, to):
    """Use the fallback path: an OS move loop can't be driven from a test."""
    monkeypatch.setattr(dash, "windowHandle", lambda: None)
    monkeypatch.setattr(dash, "grabMouse", lambda: None)
    monkeypatch.setattr(dash, "releaseMouse", lambda: None)
    grab = dash.geometry().bottomRight()
    dash._start_window_move(grab)
    assert dash._window_busy()
    dash._manual_move_to(grab + to - dash.pos())
    assert dash._end_manual_move()
    assert not dash._user_moving


def test_move_puts_the_notice_away_then_brings_it_back(dashboard, monkeypatch):
    height = dashboard.height()
    open_drawer(dashboard)
    target = QPoint(60, 20)
    manual_move(dashboard, monkeypatch, target)

    assert dashboard.height() == height
    assert dashboard.pos() == target
    assert window_placement.saved_anchor(dashboard.config) == QPoint(60 + dashboard.width(), 20)

    QTest.qWait(1200)
    assert dashboard.notice_center.drawer_h > 0
    assert dashboard.notice_center.drawer.anchored_top  # free windows grow downward
    assert dashboard.pos() == target


def test_reset_with_a_notice_out(dashboard, monkeypatch):
    bottom = dashboard.y() + dashboard.height()
    manual_move(dashboard, monkeypatch, QPoint(60, 20))
    open_drawer(dashboard)
    dashboard.reset_window_position()
    QTest.qWait(1200)

    assert window_placement.saved_anchor(dashboard.config) is None
    assert not dashboard.notice_center.drawer.anchored_top
    assert dashboard.y() + dashboard.height() == bottom


def test_click_without_drag_keeps_the_window_on_the_tray(dashboard, monkeypatch):
    manual_move(dashboard, monkeypatch, dashboard.pos())
    assert window_placement.saved_anchor(dashboard.config) is None
    assert not dashboard._is_free_positioned()


def test_notices_are_held_while_dragging(dashboard, monkeypatch):
    monkeypatch.setattr(dashboard, "windowHandle", lambda: None)
    monkeypatch.setattr(dashboard, "grabMouse", lambda: None)
    monkeypatch.setattr(dashboard, "releaseMouse", lambda: None)
    dashboard._start_window_move(dashboard.geometry().bottomRight())
    assert dashboard.notice_center._held
    dashboard._end_manual_move()
    assert not dashboard.notice_center._held


def test_a_new_drag_keeps_ignoring_focus_loss(dashboard, monkeypatch):
    manual_move(dashboard, monkeypatch, QPoint(60, 20))
    assert dashboard._ignore_focus_loss
    dashboard._start_window_move(dashboard.geometry().bottomRight())
    QTest.qWait(400)  # longer than the previous move's focus guard
    assert dashboard._ignore_focus_loss
    dashboard._end_manual_move()


def test_option_off_means_no_move_zone(dashboard):
    dashboard.config["appearance"][window_placement.ENABLED_KEY] = False
    assert not dashboard.window_move_available()
    assert not dashboard._in_move_zone(dashboard.width() - 1, dashboard.height() - 1)
