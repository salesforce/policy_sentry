import unittest
from policy_sentry.analysis.analyze import analyze_by_access_level
from policy_sentry.analysis.expand import determine_actions_to_expand, get_expanded_policy


class PolicyExpansionTestCase(unittest.TestCase):
    def test_policy_expansion(self):
        """command.expand_policy.get_expanded_policy: Test the expansion of the cloud9 service"""
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "TestSID",
                    "Effect": "Allow",
                    "Action": ["cloud9:*"],
                    "Resource": "*",
                }
            ],
        }
        output = get_expanded_policy(policy)
        # print(json.dumps(output, indent=4))
        desired_output = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "TestSID",
                    "Effect": "Allow",
                    "Action": [
                        "cloud9:CreateEnvironmentEC2",
                        "cloud9:CreateEnvironmentMembership",
                        "cloud9:DeleteEnvironment",
                        "cloud9:DeleteEnvironmentMembership",
                        "cloud9:DescribeEnvironmentMemberships",
                        "cloud9:DescribeEnvironmentStatus",
                        "cloud9:DescribeEnvironments",
                        "cloud9:GetUserSettings",
                        "cloud9:ListEnvironments",
                        "cloud9:ListTagsForResource",
                        "cloud9:TagResource",
                        "cloud9:UntagResource",
                        "cloud9:UpdateEnvironment",
                        "cloud9:UpdateEnvironmentMembership",
                        "cloud9:UpdateUserSettings",
                    ],
                    "Resource": "*",
                }
            ],
        }
        expected_statement_ids = ["TestSID"]
        for statement in output.get("Statement"):
            self.assertTrue(statement.get("Sid") in expected_statement_ids)
        expected_actions = [
            "cloud9:CreateEnvironmentEC2",
            "cloud9:CreateEnvironmentMembership",
            "cloud9:DeleteEnvironment",
            "cloud9:DeleteEnvironmentMembership",
            "cloud9:DescribeEnvironmentMemberships",
            "cloud9:DescribeEnvironmentStatus",
            "cloud9:DescribeEnvironments",
            "cloud9:GetUserSettings",
            "cloud9:ListEnvironments",
            "cloud9:ListTagsForResource",
            "cloud9:TagResource",
            "cloud9:UntagResource",
            "cloud9:UpdateEnvironment",
            "cloud9:UpdateEnvironmentMembership",
            "cloud9:UpdateUserSettings",
        ]
        for action in expected_actions:
            self.assertTrue(action in output["Statement"][0]["Action"])

    def test_policy_expansion_keeps_deny_and_not_action(self):
        """get_expanded_policy: Deny and NotAction statements are expanded instead of being emptied"""
        # looked up instead of hard-coded, so that IAM database updates do not break this test
        describe_actions = determine_actions_to_expand(["cloud9:Describe*"])
        self.assertIn("cloud9:DescribeEnvironments", describe_actions)
        test_cases = [
            ("Deny", "Action", ["cloud9:Describe*"], describe_actions),
            ("Deny", "Action", "cloud9:Describe*", describe_actions),
            ("Deny", "Action", "s3:DeleteBucket", ["s3:DeleteBucket"]),
            ("Allow", "NotAction", ["cloud9:Describe*"], describe_actions),
            ("Allow", "NotAction", "cloud9:Describe*", describe_actions),
            ("Deny", "NotAction", ["s3:DeleteBucket"], ["s3:DeleteBucket"]),
        ]
        for effect, element, value, expected in test_cases:
            statement = {"Sid": "TestSID", "Effect": effect, element: value, "Resource": "*"}
            for as_list in (True, False):
                with self.subTest(effect=effect, element=element, value=value, as_list=as_list):
                    policy = {"Version": "2012-10-17", "Statement": [statement] if as_list else statement}
                    output = get_expanded_policy(policy)["Statement"]
                    result = output[0] if as_list else output
                    self.assertEqual(result, {**statement, element: expected})

    def test_analysis_still_ignores_deny_and_not_action(self):
        """analyze_by_access_level: Deny and NotAction statements do not count as granted actions"""
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {"Effect": "Allow", "Action": ["s3:DeleteBucket"], "Resource": "*"},
                {"Effect": "Deny", "Action": ["s3:CreateBucket"], "Resource": "*"},
                {"Effect": "Allow", "NotAction": ["s3:PutObject"], "Resource": "*"},
            ],
        }
        self.assertEqual(analyze_by_access_level(policy, "Write"), ["s3:DeleteBucket"])
