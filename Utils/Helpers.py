import secrets
import string
import time

# Number of seconds until the monthly leaderboard reset for each month.
# Kept as a lookup table instead of a twelve-branch if/elif chain.
_MONTH_SECONDS = (
    0,  # January is index 1 in struct_time
    2764800,  # January
    2505600,  # February
    2764800,  # March
    2678400,  # April
    2764800,  # May
    2678400,  # June
    2764800,  # July
    2764800,  # August
    2678400,  # September
    2764800,  # October
    2678400,  # November
    2764800,  # December
)

_ALPHANUMERIC = string.ascii_letters + string.digits


class Helpers:

    @staticmethod
    def randomStringDigits(length=40):
        """Generate a session token of random letters and digits."""
        return ''.join(secrets.choice(_ALPHANUMERIC) for _ in range(length))

    @staticmethod
    def _randomNineDigitId():
        # Always nine digits: never silently drop a leading zero.
        return 100_000_000 + secrets.randbelow(900_000_000)

    @staticmethod
    def randomID():
        return Helpers._randomNineDigitId()

    @staticmethod
    def randomClubID():
        return Helpers._randomNineDigitId()

    @staticmethod
    def LeaderboardTimer():
        result = time.localtime(int(time.time()))
        day = (
            result.tm_sec
            + (result.tm_min * 60)
            + (result.tm_hour * 3600)
            + (result.tm_mday * 86400)
        )
        return _MONTH_SECONDS[result.tm_mon] - day

    @staticmethod
    def EventTimer():
        result = time.localtime(int(time.time()))
        return 86400 - (result.tm_sec + (result.tm_min * 60) + (result.tm_hour * 3600))
