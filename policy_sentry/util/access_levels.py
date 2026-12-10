"""
Util methods for handling operations relating to access levels.
All of these access_levels methods are specific to policy sentry internals."""

from __future__ import annotations

import logging
import sys

logger = logging.getLogger(__name__)

# The access levels Policy Sentry stores, from highest to lowest impact. The AWS Service Authorization Reference
# can list more than one level for an action in the same cell (for example "Permissions management, Write" or
# "Tagging, Write"). In that case the highest-impact level is used, which matches the IsPermissionManagement /
# IsTaggingOnly flags of the AWS Service Reference.
ACCESS_LEVELS_BY_IMPACT = ("Permissions management", "Tagging", "Write", "List", "Read")


def normalize_access_level(provided_access_level: str) -> str | None:
    """
    Return the single access level for the text scraped from the documentation.

    "Write" -> "Write", "Permissions management, Write" -> "Permissions management".
    Returns None if the text does not contain a known access level.
    """
    parts = {part.strip().lower() for part in provided_access_level.split(",") if part.strip()}
    for level in ACCESS_LEVELS_BY_IMPACT:
        if level.lower() in parts:
            return level
    return None


def explicit_access_level_override(service_override_config: dict[str, list[str]], action_name: str) -> str | None:
    """Return the access level that the override config sets for this action, or None if it sets none."""
    try:
        for access_level, actions_list in service_override_config.items():
            if action_name.lower() in actions_list:
                return access_level
    except AttributeError as a_e:
        logger.debug(f"AttributeError: {a_e}\nService overrides config is {service_override_config}")
    return None


def override_access_level(
    service_override_config: dict[str, list[str]],
    action_name: str,
    provided_access_level: str,
) -> str | None:
    """
    Given the service-specific override config, determine whether or not the
    override config tells us to override the access level in the documentation.

    Arguments:
        service_override_config: Given that the name
        action_name: The name of the action
        provided_access_level: Read, Write, List, Tagging, or 'Permissions management'.
    """
    real_access_level = None  # This will hold the real access level
    try:
        for access_level, actions_list in service_override_config.items():
            # If it exists in the list, then set the real_access_level to the key (key is read, write, list, etc.)
            # Once we meet this condition, break the loop so we can return the value
            if action_name.lower() in actions_list:
                real_access_level = access_level
                break
    except AttributeError as a_e:
        logger.debug(f"AttributeError: {a_e}\nService overrides config is {service_override_config}")
    # first index will contain the access level given in the override config for that action.
    # since we break the loop, we know it only contains one value.
    if real_access_level and real_access_level != provided_access_level:
        # If AWS hasn't fixed their documentation yet, then our YAML override cfg will not match their documentation.
        # Therefore, accept our override instead.
        return real_access_level
        # Otherwise, they have fixed their documentation because our override file matches their documentation.
        # Therefore, return false because we don't need to override

    return None


def transform_access_level_text(access_level: str) -> str:
    """This takes the Click choices for access levels, like permissions-management, and
    returns the text format matching that access level, but in the format that the database expects
    """
    if access_level == "read":
        level = "Read"
    elif access_level == "write":
        level = "Write"
    elif access_level == "list":
        level = "List"
    elif access_level == "tagging":
        level = "Tagging"
    elif access_level == "permissions-management":
        level = "Permissions management"
    else:
        logger.debug("Error: Please specify the correct access level.")
        sys.exit(0)
    return level


def determine_access_level_override(
    service: str,
    action_name: str,
    provided_access_level: str,
    service_override_config: dict[str, list[str]],
) -> str | None:
    """
    Arguments:
        service: service, like iam
        action_name: action name, like ListUsers
        provided_access_level: The access level provided in the scraping process
        service_override_config: Specific to each service. returned by get_action_overrides_from_yml
    """
    # An explicit override in the YAML file wins, whatever the documentation says (even a combined level).
    explicit = explicit_access_level_override(service_override_config, action_name)
    if explicit:
        return explicit if explicit != provided_access_level else None
    # No override for this action: use the documented level, reduced to a single level if AWS lists several.
    # Using str.lower to make sure we don't get failing cases if there are minor capitalization differences.
    normalized = normalize_access_level(provided_access_level)
    if normalized is None:
        logger.debug(
            "Unknown error - determine_override_status() can't determine the access level of %s:%s during "
            "the scraping process. The provided access level was %s. Exiting...",
            service,
            action_name.lower(),
            provided_access_level,
        )
        sys.exit()
    return normalized if normalized != provided_access_level else None
