"""Private profile fields are never accepted by the guest match endpoint."""

LIMITS = {
    "fullName": 150,
    "email": 254,
    "gpa": 12,
    "level": 32,
    "interests": 1000,
    "region": 70,
    "citizenship": 70,
    "major": 150,
    "school": 200,
    "achievements": 6000,
    "background": 16000,
    "objective": 3000,
    "degree": 100,
}


def valid_profile(profile):
    if not isinstance(profile, dict):
        return False
    return all(
        key in LIMITS
        and isinstance(value, str)
        and len(value) <= LIMITS[key]
        and "\0" not in value
        for key, value in profile.items()
    )
