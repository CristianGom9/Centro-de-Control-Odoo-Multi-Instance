CRITICAL_GROUP_KEYWORDS = [
    "admin",
    "administrator",
    "settings",
    "access rights",
    "technical"
]


def filter_critical_groups(groups):
    return [
        g for g in groups
        if any(k in g.lower() for k in CRITICAL_GROUP_KEYWORDS)
    ]
