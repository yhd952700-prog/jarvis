"""jarvis-core console entry point (declared in pyproject)."""


def main() -> int:
    print("jarvis-core: retry, circuit_breaker, metrics, logging, "
          "config, health")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
