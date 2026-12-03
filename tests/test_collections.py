import unittest

from star_language.errors import ParseError, RuntimeStarError
from star_language.interpreter import Interpreter
from star_language.lexer import tokenize
from star_language.parser import parse


def execute(source, max_steps=100_000):
    output = []
    Interpreter(output.append, max_steps=max_steps).execute(parse(source))
    return output


class CollectionLexerTests(unittest.TestCase):
    def test_collection_punctuation_is_tokenized(self):
        tokens = tokenize('[{"name": player.name[0]}]')
        self.assertEqual(
            [token.kind for token in tokens[:-1]],
            ["[", "{", "STRING", ":", "IDENT", ".", "IDENT", "[", "NUMBER", "]", "}", "]"],
        )


class CollectionParserTests(unittest.TestCase):
    def test_parses_multiline_nested_collection_literals(self):
        program = parse(
            'remember player as {\n'
            'name: "Alex"\n'
            'inventory: ["sword", {"potion": 2}]\n'
            '}\n'
        )
        self.assertEqual(len(program), 1)

    def test_rejects_duplicate_dictionary_keys(self):
        with self.assertRaisesRegex(ParseError, "Duplicate dictionary key"):
            parse('show {name: "Alex", name: "Sam"}\n')


class CollectionInterpreterTests(unittest.TestCase):
    def test_list_creation_display_and_at_or_bracket_indexing(self):
        self.assertEqual(
            execute('remember inventory as ["sword", "shield", "potion"]\nshow inventory\nshow inventory at 0\nshow inventory[1]\n'),
            [["sword", "shield", "potion"], "sword", "shield"],
        )

    def test_dictionary_creation_and_dot_or_string_key_access(self):
        self.assertEqual(
            execute(
                'remember player as {\nname: "Alex"\nhealth: 100\n}\n'
                'show player.name\nshow player["health"]\n'
            ),
            ["Alex", 100],
        )

    def test_nested_collections_and_updates(self):
        self.assertEqual(
            execute(
                'remember game as {player: {health: 100}, bags: [["key", "map"]]}\n'
                'change game.player.health to 90\n'
                'change game.bags at 0 at 1 to "compass"\n'
                'show game.player.health\nshow game["bags"][0][1]\n'
            ),
            [90, "compass"],
        )

    def test_updates_list_and_dictionary_elements_by_index(self):
        self.assertEqual(
            execute(
                'remember items as [1, 2]\n'
                'change items at 1 to 5\n'
                'remember stats as {"health": 10}\n'
                'set stats["health"] to 20\n'
                'show items\nshow stats.health\n'
            ),
            [[1, 5], 20],
        )

    def test_change_by_updates_nested_dictionary_property(self):
        self.assertEqual(
            execute(
                'remember stats as {rounds: 1}\n'
                'change stats.rounds by 2\n'
                'show stats.rounds\n'
            ),
            [3],
        )

    def test_computed_index_requires_and_accepts_parentheses(self):
        self.assertEqual(
            execute(
                'remember items as ["zero", "one", "two"]\n'
                'remember index as 1\n'
                'show items at (index + 1)\n'
            ),
            ["two"],
        )

    def test_add_and_remove_list_values(self):
        self.assertEqual(
            execute(
                'remember inventory as ["sword", "shield"]\n'
                'add "bow" to inventory\n'
                'remove "shield" from inventory\n'
                'show inventory\n'
            ),
            [["sword", "bow"]],
        )

    def test_each_loop_iterates_values_and_dictionary_keys(self):
        self.assertEqual(
            execute(
                'remember items as ["a", "b"]\n'
                'repeat for each item in items\nshow item\nend\n'
                'remember player as {name: "Alex", health: 100}\n'
                'repeat for each key in player\nshow key\nend\n'
            ),
            ["a", "b", "name", "health"],
        )

    def test_iteration_variable_is_local_to_each_iteration(self):
        self.assertEqual(
            execute(
                'remember item as "outside"\n'
                'repeat for each item in ["inside"]\nshow item\nend\n'
                'show item\n'
            ),
            ["inside", "outside"],
        )

    def test_nested_collection_iteration(self):
        self.assertEqual(
            execute(
                'remember rows as [[1, 2], [3, 4]]\n'
                'repeat for each row in rows\n'
                'repeat for each cell in row\nshow cell\nend\n'
                'end\n'
            ),
            [1, 2, 3, 4],
        )

    def test_iteration_uses_snapshot_when_source_list_changes(self):
        self.assertEqual(
            execute(
                'remember items as ["first"]\n'
                'repeat for each item in items\n'
                'add "later" to items\n'
                'show item\n'
                'end\n'
                'show items\n'
            ),
            ["first", ["first", "later"]],
        )

    def test_collection_literals_are_fresh_instances(self):
        self.assertEqual(
            execute('remember first as []\nremember second as []\nadd 1 to first\nshow second\n'),
            [[]],
        )

    def test_aliases_share_mutable_collection(self):
        self.assertEqual(
            execute('remember first as [1]\nremember second as first\nadd 2 to first\nshow second\n'),
            [[1, 2]],
        )

    def test_collection_equality_checks_nested_types(self):
        self.assertEqual(
            execute(
                'show [true] is equal to [1]\n'
                'show {"value": true} is equal to {"value": 1}\n'
                'show [1, {"ok": false}] is equal to [1, {"ok": false}]\n'
            ),
            [False, False, True],
        )

    def test_index_and_property_errors_are_clear(self):
        cases = [
            ('show items at 4\n', "out of range"),
            ('show items at "0"\n', "indices must be integers"),
            ('show data[1]\n', "indices must be strings"),
            ('show data.missing\n', "no key 'missing'"),
            ('show 1 at 0\n', "Only lists and dictionaries"),
        ]
        for suffix, message in cases:
            with self.subTest(message=message):
                source = 'remember items as [1]\nremember data as {name: "Alex"}\n' + suffix
                with self.assertRaisesRegex(RuntimeStarError, message):
                    execute(source)

    def test_mutation_and_iteration_type_errors(self):
        cases = [
            ('add 1 to value\n', "'add ... to' requires a list"),
            ('remove 1 from value\n', "'remove ... from' requires a list"),
            ('repeat for each item in value\nshow item\nend\n', "requires a list or dictionary"),
            ('change value at 0 to 2\n', "Only lists and dictionaries"),
        ]
        for statement, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(RuntimeStarError, message):
                    execute('remember value as 1\n' + statement)

    def test_invalid_assignment_index_and_missing_dictionary_key(self):
        cases = [
            ('change items at 1 to 9\n', "out of range"),
            ('change data.missing to 2\n', "no key 'missing'"),
        ]
        for statement, message in cases:
            with self.subTest(message=message):
                source = 'remember items as [1]\nremember data as {name: "Alex"}\n' + statement
                with self.assertRaisesRegex(RuntimeStarError, message):
                    execute(source)

    def test_remove_reports_missing_value(self):
        with self.assertRaisesRegex(RuntimeStarError, "Value was not found"):
            execute('remember items as [1]\nremove 2 from items\n')

    def test_remove_uses_strict_deep_equality(self):
        self.assertEqual(
            execute(
                "remember values as [[true], [1]]\n"
                "remove [1] from values\n"
                "show values\n"
            ),
            [[[True]]],
        )

    def test_loop_iteration_counts_toward_execution_limit(self):
        with self.assertRaisesRegex(RuntimeStarError, "Execution limit"):
            execute(
                'remember items as [1, 2, 3]\n'
                'repeat for each item in items\nshow item\nend\n',
                max_steps=3,
            )
