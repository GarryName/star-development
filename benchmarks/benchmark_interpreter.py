import argparse
import statistics
import time
import tracemalloc

from star_language.interpreter import Interpreter
from star_language.parser import parse


SOURCE = (
    "remember total as 0\n"
    "repeat 5000 times\n"
    "change total by 1\n"
    "end\n"
    "show total\n"
)


def measure(operation, repeats: int) -> list[float]:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        operation()
        samples.append(time.perf_counter() - start)
    return samples


def main() -> int:
    parser = argparse.ArgumentParser(description="STAR parse and interpreter microbenchmark.")
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")

    parse_samples = measure(lambda: parse(SOURCE), args.repeats)
    program = parse(SOURCE)
    execute = lambda: Interpreter(lambda _: None, max_steps=100_000).execute(program)
    execute_samples = measure(execute, args.repeats)

    tracemalloc.start()
    parse(SOURCE)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"parse median: {statistics.median(parse_samples):.6f}s")
    print(f"execute median: {statistics.median(execute_samples):.6f}s")
    print(f"parse peak memory: {peak} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
