"""Control logic for routing detected trash categories to hardware bins."""

BIN_MAPPING = {
    "paper": "BIN_1",
    "plastic": "BIN_2",
    "glass": "BIN_3",
    "other": "BIN_4",
}


def category_to_bin(category: str) -> str:
    """Map a detected category to the target hardware bin identifier."""
    normalized_category = category.strip().lower()
    return BIN_MAPPING.get(normalized_category, BIN_MAPPING["other"])


def execute_action(category: str) -> None:
    """Print the target bin for the detected category.

    This is the integration point for future servo or motor control.
    """
    target_bin = category_to_bin(category)
    print(f"Activating {target_bin} for category: {category}")
