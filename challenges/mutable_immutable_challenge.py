"""Five practice exercises. Starter snippets are intentionally unfinished."""

EXERCISES = [
    {
        "title": "Exercise 1 — List aliasing",
        "problem": (
            "Make two names refer to one list. Change the list through one "
            "name, then observe what the other name displays."
        ),
        "starter": """items = ["pen", "notebook"]
other_name = ...  # Make this name refer to the same list.

# TODO: Add one item through items and inspect other_name.
""",
        "expected": (
            "After the mutation, both names display the changed list. "
            "Check whether they refer to the same object."
        ),
    },
    {
        "title": "Exercise 2 — Immutable reassignment",
        "problem": (
            "Keep an old reference to an integer, then increase a second "
            "variable and compare both values."
        ),
        "starter": """level = 40
old_level = ...

# TODO: Reassign level to a value one greater than before.
# TODO: Print both values.
""",
        "expected": (
            "The changed variable has the new integer value; the saved "
            "reference keeps the original value."
        ),
    },
    {
        "title": "Exercise 3 — Identity vs equality",
        "problem": (
            "Create two separate lists with the same contents. Compare them "
            "using both identity and equality."
        ),
        "starter": """first = ["maple", "oak"]
second = ...

# TODO: Print first is second and first == second.
""",
        "expected": (
            "The lists should have equal values but should not be the same "
            "object. Do not use integer or string interning for this exercise."
        ),
    },
    {
        "title": "Exercise 4 — The shallow-copy nested-list bug",
        "problem": (
            "Make a shallow copy of a nested list. Change an inner list and "
            "investigate why the copy also appears to change."
        ),
        "starter": """import copy

original = [["north"], ["south"]]
copied = ...

# TODO: Mutate an inner list in original.
# TODO: Compare original and copied.
""",
        "expected": (
            "The outer lists are separate, but the nested list changed in "
            "original is also visible through copied."
        ),
    },
    {
        "title": "Exercise 5 — Deep-copy behavior",
        "problem": (
            "Deep-copy a nested list, then mutate both the outer list and an "
            "inner list in the original."
        ),
        "starter": """import copy

original = [["tea", "coffee"], ["water"]]
copied = ...

# TODO: Append a new inner list to original.
# TODO: Add a drink to one of original's inner lists.
# TODO: Inspect copied after each mutation.
""",
        "expected": (
            "The deep copy keeps its original nested data when the original's "
            "outer and inner lists are changed."
        ),
    },
]


def main() -> None:
    print("Mutable and Immutable Objects — Practice Challenges")
    print("Complete each starter snippet in your own scratch file.")
    print("No solutions are included in this module.\n")

    for exercise in EXERCISES:
        print(exercise["title"])
        print(f"Problem: {exercise['problem']}")
        print("Starter code:")
        print(exercise["starter"])
        print(f"Expected behavior: {exercise['expected']}")
        print("-" * 72)


if __name__ == "__main__":
    main()
