from datetime import date, timedelta
from secrets import choice


class DutySelector:
    @staticmethod
    def select_user(candidates: list[int]) -> int:
        if not candidates:
            raise ValueError("No candidates available")
        return choice(candidates)

    @staticmethod
    def week_bounds(target: date) -> tuple[date, date]:
        start = target - timedelta(days=target.weekday())
        end = start + timedelta(days=6)
        return start, end
