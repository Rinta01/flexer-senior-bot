import pytest
from app.services.duty_selector import DutySelector


def test_select_user():
    users = [1, 2, 3]
    selected = DutySelector.select_user(users)
    assert selected in users


def test_empty_candidates():
    with pytest.raises(ValueError):
        DutySelector.select_user([])
