from typing import Literal

from pydantic import BaseModel, Field

skills = {
    "Mira Shah": ["API"],
    "Theo Lim": ["API", "Data"],
    "Hana Park": ["API", "UI"],
    "Sam Ortiz": ["QA", "UI"],
}


class Issue(BaseModel):
    key: str
    title: str
    owner: str
    skill: str
    hours: int = Field(gt=0)
    points: int = Field(gt=0)
    mandatory: bool = False
    after: tuple[str, ...] = ()


def issue(num, title, owner, skill, h, p, m=False, after=()):
    return Issue(
        key=f"PAY-{num}",
        title=title,
        owner=list(skills)[owner],
        skill=skill,
        hours=h,
        points=p,
        mandatory=m,
        after=after,
    )


sprint = [
    issue(142, "Retry failed transfers", 0, "API", 7, 13, True),
    issue(143, "Release QA", 3, "QA", 3, 8, True, ("PAY-142",)),
    issue(144, "Payout details", 2, "UI", 5, 8),
    issue(145, "Ledger export", 1, "Data", 4, 5),
    issue(146, "Filter chips", 3, "UI", 3, 2),
    issue(147, "Fee rounding", 2, "API", 2, 3),
]
urgent = issue(148, "Tax hotfix", 0, "API", 3, 8, True)


class Board(BaseModel):
    away: Literal["Mira Shah", "Theo Lim", "Sam Ortiz", "Hana Park", "Nobody"] = (
        "Mira Shah"
    )
    deadline: int = Field(10, ge=6, le=14)
    reserve: int = Field(4, ge=0, le=8)
    hotfix: bool = False
    github: bool = True

    def tickets(self):
        return sprint + ([urgent] if self.hotfix else [])

    def starts(self):
        return {
            name: (self.reserve if self.github and name == "Theo Lim" else 0)
            for name in skills
            if name != self.away
        }
