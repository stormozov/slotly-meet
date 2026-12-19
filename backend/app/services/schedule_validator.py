from app.exceptions import AppException
from app.schemas.schedule import ScheduleRuleIn


def check_intervals_overlap(rules: list[ScheduleRuleIn]) -> None:
    """
    Проверяет пересечения интервалов внутри одного дня недели.
    Стыковка (end == next.start) считается допустимой.
    """
    if not rules:
        return

    by_day: dict[int, list[ScheduleRuleIn]] = {}
    for rule in rules:
        by_day.setdefault(rule.day_of_week, []).append(rule)

    for day, day_rules in by_day.items():
        day_rules.sort(key=lambda r: r.start_local)

        for i in range(len(day_rules) - 1):
            current = day_rules[i]
            next_rule = day_rules[i + 1]

            if next_rule.start_local < current.end_local:
                raise AppException(
                    "INTERVALS_OVERLAP",
                    "Intervals overlap",
                    422,
                    {
                        "day_of_week": day,
                        "intervals": [
                            {
                                "start": str(current.start_local),
                                "end": str(current.end_local),
                            },
                            {
                                "start": str(next_rule.start_local),
                                "end": str(next_rule.end_local),
                            },
                        ],
                    },
                )
