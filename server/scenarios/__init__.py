from server.scenarios.bad_deploy import SCENARIO as BAD_DEPLOY
from server.scenarios.db_overload import SCENARIO as DB_OVERLOAD
from server.scenarios.high_latency import SCENARIO as HIGH_LATENCY
from server.scenarios.memory_leak import SCENARIO as MEMORY_LEAK

ALL_SCENARIOS = [DB_OVERLOAD, MEMORY_LEAK, BAD_DEPLOY, HIGH_LATENCY]

__all__ = ["ALL_SCENARIOS", "DB_OVERLOAD", "MEMORY_LEAK", "BAD_DEPLOY", "HIGH_LATENCY"]
