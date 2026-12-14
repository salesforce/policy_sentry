import unittest
from policy_sentry.util.access_levels import determine_access_level_override, normalize_access_level
from policy_sentry.shared.awsdocs import get_action_access_level_overrides_from_yml


class AccessLevelOverride(unittest.TestCase):
    def test_passing_overall_iam_action_override(self):
        """test_passing_overall_iam_action_override: Tests iam:CreateAccessKey
        (in overrides file as Permissions management, but in the AWS docs as Write)"""
        desired_result = "Permissions management"
        action_overrides = get_action_access_level_overrides_from_yml("iam")
        result = determine_access_level_override("iam", "CreateAccessKey", "Write", action_overrides)
        self.assertEqual(result, desired_result)

    def test_overrides_yml_config(self):
        """test_overrides_yml_config: Tests the format of the overrides yml file for the RAM service"""
        desired_result = {
            "Permissions management": [
                "acceptresourceshareinvitation",
                "associateresourceshare",
                "createresourceshare",
                "deleteresourceshare",
                "disassociateresourceshare",
                "enablesharingwithawsorganization",
                "rejectresourceshareinvitation",
                "updateresourceshare",
            ],
            "Tagging": ["tagresource", "untagresource"],
        }
        ram_action_overrides = get_action_access_level_overrides_from_yml("ram")
        self.assertDictEqual(ram_action_overrides, desired_result)


class CombinedAccessLevels(unittest.TestCase):
    """The AWS documentation can list two access levels in one cell, like "Permissions management, Write"."""

    def test_explicit_override_wins_over_combined_level(self):
        """organizations:AttachPolicy is documented as "Permissions management, Write" and overridden in the YAML file."""
        overrides = get_action_access_level_overrides_from_yml("organizations")
        result = determine_access_level_override(
            "organizations", "AttachPolicy", "Permissions management, Write", overrides
        )
        self.assertEqual(result, "Permissions management")

    def test_explicit_override_wins_over_tagging_write(self):
        """aoss:TagResource is documented as "Tagging, Write" and overridden as Tagging."""
        overrides = get_action_access_level_overrides_from_yml("aoss")
        result = determine_access_level_override("aoss", "TagResource", "Tagging, Write", overrides)
        self.assertEqual(result, "Tagging")

    def test_explicit_override_wins_over_unknown_level(self):
        """An action with an override does not depend on the documented text."""
        overrides = get_action_access_level_overrides_from_yml("iam")
        result = determine_access_level_override("iam", "CreateAccessKey", "Something new", overrides)
        self.assertEqual(result, "Permissions management")

    def test_combined_level_without_override_uses_highest_impact(self):
        """An action without an override, in a service with overrides, keeps a single level: the highest-impact one."""
        overrides = get_action_access_level_overrides_from_yml("organizations")
        self.assertEqual(
            determine_access_level_override(
                "organizations", "NotInOverrides", "Permissions management, Write", overrides
            ),
            "Permissions management",
        )
        self.assertEqual(
            determine_access_level_override("organizations", "NotInOverrides", "Tagging, Write", overrides), "Tagging"
        )
        self.assertEqual(
            determine_access_level_override(
                "organizations", "NotInOverrides", "Write, Permissions management", overrides
            ),
            "Permissions management",
        )

    def test_single_level_without_override_is_unchanged(self):
        overrides = get_action_access_level_overrides_from_yml("organizations")
        self.assertIsNone(determine_access_level_override("organizations", "NotInOverrides", "Write", overrides))
        self.assertIsNone(determine_access_level_override("organizations", "NotInOverrides", "Read", overrides))

    def test_explicit_override_matching_documentation_is_not_applied(self):
        """If AWS already documents the same single level as the override, there is nothing to override."""
        overrides = get_action_access_level_overrides_from_yml("organizations")
        self.assertIsNone(
            determine_access_level_override("organizations", "AttachPolicy", "Permissions management", overrides)
        )

    def test_unknown_level_without_override_still_exits(self):
        overrides = get_action_access_level_overrides_from_yml("organizations")
        with self.assertRaises(SystemExit):
            determine_access_level_override("organizations", "NotInOverrides", "Something new", overrides)

    def test_normalize_access_level(self):
        self.assertEqual(normalize_access_level("Write"), "Write")
        self.assertEqual(normalize_access_level("permissions management"), "Permissions management")
        self.assertEqual(normalize_access_level("Permissions management, Write"), "Permissions management")
        self.assertEqual(normalize_access_level("Tagging, Write"), "Tagging")
        self.assertEqual(normalize_access_level("List, Read"), "List")
        self.assertIsNone(normalize_access_level("Something new"))
        self.assertIsNone(normalize_access_level(""))
