import unittest

from star_language.errors import RuntimeStarError
from star_language.host import HostAPI, NativeAction
from star_language.interpreter import Interpreter
from star_language.parser import parse


class HostAPITests(unittest.TestCase):
    def test_registered_host_module_is_usable_from_star(self):
        api = HostAPI()
        api.register_module(
            "engine",
            {"double": NativeAction(lambda args: args[0] * 2, 1, 1)},
        )
        output = []
        interpreter = Interpreter(output.append, host_api=api)
        interpreter.execute(parse('use host engine as game\nshow game.double(21)\n'))
        self.assertEqual(output, [42])

    def test_host_actions_receive_copies_and_return_star_values(self):
        api = HostAPI()
        api.register_module(
            "inventory",
            {"append": NativeAction(lambda args: args[0] + [args[1]], 2, 2)},
        )
        output = []
        Interpreter(output.append, host_api=api).execute(
            parse('use host inventory as inv\nremember items as [1]\nshow inv.append(items, 2)\nshow items\n')
        )
        self.assertEqual(output, [[1, 2], [1]])

    def test_host_module_names_and_values_are_validated(self):
        api = HostAPI()
        with self.assertRaisesRegex(ValueError, "reserved"):
            api.register_module("math", {})
        with self.assertRaisesRegex(ValueError, "reserved"):
            api.register_module("console", {})
        with self.assertRaisesRegex(TypeError, "must be callable"):
            api.register_module("invalid", {"call": NativeAction(None, 0, 0)})
        api.register_module("custom", {"bad": NativeAction(lambda _: object(), 0, 0)})
        with self.assertRaisesRegex(RuntimeStarError, "Values must be"):
            Interpreter(lambda _: None, host_api=api).execute(
                parse("use host custom as c\nshow c.bad()\n")
            )

    def test_host_action_arity_limits_must_be_integers(self):
        with self.assertRaisesRegex(ValueError, "minimum_arguments"):
            HostAPI().register_module("invalid", {"call": NativeAction(lambda _: None, 1.5, 2)})
        with self.assertRaisesRegex(ValueError, "maximum_arguments"):
            HostAPI().register_module("invalid", {"call": NativeAction(lambda _: None, 1, 2.5)})

    def test_host_exception_is_a_source_located_star_error(self):
        api = HostAPI()

        def fail(_):
            raise ValueError("device unavailable")

        api.register_module("device", {"read": NativeAction(fail, 0, 0)})
        with self.assertRaisesRegex(RuntimeStarError, "Host action 'read' failed: ValueError"):
            Interpreter(lambda _: None, host_api=api).execute(
                parse("use host device as d\nshow d.read()\n")
            )

    def test_event_bridge_invokes_star_action_and_returns_result(self):
        api = HostAPI()
        output = []
        interpreter = Interpreter(output.append, host_api=api)
        interpreter.execute(
            parse(
                "create action welcome(name)\n"
                'return "Welcome " + name\n'
                "end\n"
                "use host events as events\n"
                'do events.bind("user_joined", "welcome")\n'
                'show events.emit("user_joined", "Mira")\n'
            )
        )
        self.assertEqual(output, [["Welcome Mira"]])

    def test_events_can_be_emitted_by_host_api(self):
        api = HostAPI()
        api.register_module("engine", {"identity": NativeAction(lambda args: args[0], 1, 1)})
        output = []
        interpreter = Interpreter(output.append, host_api=api)
        interpreter.execute(
            parse(
                "create action receive(value)\nshow value\nend\n"
                "use host events as events\n"
                'do events.bind("tick", "receive")\n'
            )
        )
        self.assertEqual(api.emit("tick", [17]), [None])
        self.assertEqual(output, [17])

    def test_events_rejects_unknown_star_callback(self):
        api = HostAPI()
        interpreter = Interpreter(lambda _: None, host_api=api)
        with self.assertRaisesRegex(RuntimeStarError, "Undefined variable or action"):
            interpreter.execute(parse('use host events as e\ndo e.bind("tick", "missing")\n'))
