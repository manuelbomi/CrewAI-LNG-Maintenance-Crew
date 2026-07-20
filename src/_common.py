import os

# Prevents CrewAI's interactive "view execution traces?" prompt from
# blocking on stdin when these scripts run non-interactively.
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")


def banner(title: str) -> None:
    line = "=" * len(title)
    print(f"\n{line}\n{title}\n{line}")
