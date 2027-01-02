import json
from pathlib import Path
import unittest

from pydantic import ValidationError

from ..schemas import CharacterSheet, Ruleset
from . import resolve_sheet, validate_ruleset

ROOT = Path(__file__).resolve().parents[3]


class ContractTest(unittest.TestCase):
    def setUp(self):
        self.ruleset = Ruleset.model_validate_json(self.read("mushoku_default"))
        atlas = json.loads((ROOT / "storage/atlas/catalog/records.json").read_text())
        self.locations = {place["id"] for place in atlas["places"]}

    def read(self, name):
        return (ROOT / f"data/rulesets/{name}.json").read_text()

    def test_ruleset(self):
        validate_ruleset(self.ruleset)
        self.ruleset.resources["hp"].coefficients["unknown"] = 1
        with self.assertRaises(ValueError):
            validate_ruleset(self.ruleset)

    def test_demos(self):
        for name, expected in (
            ("sword_guild", {"hp": 50, "mana": 0, "stamina": 28}),
            ("ranoa_student", {"hp": 30, "mana": 43, "stamina": 18}),
        ):
            with self.subTest(name=name):
                sheet = CharacterSheet.model_validate_json(self.read(name))
                self.assertEqual(resolve_sheet(sheet, self.ruleset, self.locations)["resource_maxima"], expected)
                self.assertEqual(CharacterSheet.model_validate_json(sheet.model_dump_json()), sheet)

    def test_rejects_invalid_edits(self):
        data = json.loads(self.read("sword_guild"))
        data["resources"][1]["current"] = 1
        with self.assertRaises(ValueError):
            resolve_sheet(CharacterSheet.model_validate(data), self.ruleset, self.locations)
        data["resources"][1]["manual_override"] = False
        with self.assertRaises(ValidationError):
            CharacterSheet.model_validate(data)

    def test_required_fields_and_strict_values(self):
        for field in ("id", "name", "attributes", "resources", "ruleset_version"):
            with self.subTest(field=field):
                data = json.loads(self.read("sword_guild"))
                del data[field]
                with self.assertRaises(ValidationError):
                    CharacterSheet.model_validate(data)
        for field, value in (("age", -1), ("age", "24"), ("alias", ""), ("id", "../outside")):
            with self.subTest(field=field, value=value):
                data = json.loads(self.read("sword_guild"))
                data[field] = value
                with self.assertRaises(ValidationError):
                    CharacterSheet.model_validate(data)

    def test_resource_bounds_and_override_removal(self):
        data = json.loads(self.read("sword_guild"))
        self.ruleset.resources["mana"].minimum = 1
        self.ruleset.resources["mana"].maximum = 10
        mana = next(pool for pool in data["resources"] if pool["id"] == "mana")
        for invalid in (0, 11):
            with self.subTest(override=invalid):
                mana["manual_override"] = invalid
                with self.assertRaisesRegex(ValueError, "resources.mana"):
                    resolve_sheet(CharacterSheet.model_validate(data), self.ruleset, self.locations)
        for allowed in (1, 10):
            mana.update(manual_override=allowed, current=allowed)
            result = resolve_sheet(CharacterSheet.model_validate(data), self.ruleset, self.locations)
            self.assertEqual(result["resource_maxima"]["mana"], allowed)
        del mana["manual_override"]
        self.ruleset.resources["mana"].maximum = 999
        result = resolve_sheet(CharacterSheet.model_validate(data), self.ruleset, self.locations)
        self.assertEqual(result["resource_maxima"]["mana"], 12)

    def test_temporary_ruleset_renames_and_extends_catalogs(self):
        rules = json.loads(self.read("mushoku_default"))
        sheet = json.loads(self.read("ranoa_student"))
        rules["version"] += 1
        sheet["ruleset_version"] = rules["version"]
        for catalog, key, new_name in (
            ("attributes", "int", "Erudição"),
            ("resources", "mana", "Éter"),
            ("schools", "water", "Marés"),
            ("tiers", "intermediate", "Adepto"),
        ):
            rules[catalog][key]["name"] = new_name
        rules["attributes"]["focus"] = {"name": "Foco", "minimum": 0, "maximum": 20}
        rules["resources"]["resolve"] = {
            "name": "Resolução", "base": 1, "coefficients": {"focus": 2},
            "minimum": 0, "maximum": 20,
        }
        rules["derived"]["initiative"]["coefficients"]["focus"] = 2
        rules["schools"]["light"] = {"name": "Luz"}
        rules["tiers"]["specialist"] = {"name": "Especialista"}
        rules["tier_order"].append("specialist")
        sheet["attributes"].append({"id": "focus", "base": 4})
        sheet["resources"].append({"id": "resolve", "current": 9})
        sheet["masteries"].append({"track_id": "light", "tier_id": "specialist"})
        result = resolve_sheet(CharacterSheet.model_validate(sheet), Ruleset.model_validate(rules), self.locations)
        self.assertEqual(result["attributes"]["focus"], 4)
        self.assertEqual(result["resource_maxima"]["resolve"], 9)
        self.assertEqual(result["resource_maxima"]["mana"], 43)
        self.assertEqual(result["derived"]["initiative"], 19)
