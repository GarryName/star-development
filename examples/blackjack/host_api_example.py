"""Optional embedding example for STAR's v0.8 host/event API.

The Blackjack game itself runs through `star main.st`; this file only shows
how an application embedding STAR can observe a game event.
"""

from pathlib import Path

from star_language.host import HostAPI, NativeAction
from star_language.interpreter import Interpreter
from star_language.parser import parse


ROOT = Path(__file__).resolve().parent


def main() -> None:
    events: list[tuple[str, list[object]]] = []
    host = HostAPI()
    host.register_module(
        "blackjack_host",
        {
            "record": NativeAction(
                lambda args: events.append(("blackjack_round", args)) or None,
                minimum_arguments=1,
                maximum_arguments=1,
            )
        },
    )
    interpreter = Interpreter(
        output=print,
        project_root=ROOT,
        current_file=ROOT / "main.st",
        host_api=host,
    )
    interpreter.execute(
        parse(
            'use host blackjack_host as game_host\n'
            'use host events as events\n'
            'create action report(result)\n'
            'do game_host.record(result)\n'
            'return null\n'
            'end\n'
            'do events.bind("round_finished", "report")\n'
        )
    )
    host.emit("round_finished", ["example"])
    print(f"Host observed: {events}")


if __name__ == "__main__":
    main()
