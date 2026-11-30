"""Compare assignment, shallow copying, and deep copying of nested lists."""

import copy


def show_states(label: str, original: list[list[str]], assigned: list[list[str]],
                shallow: list[list[str]], deep: list[list[str]]) -> None:
    print(f"\n{label}")
    print(f"  original = {original}")
    print(f"  assigned = {assigned}")
    print(f"  shallow  = {shallow}")
    print(f"  deep     = {deep}")


def main() -> None:
    print("1. Create a nested list and three kinds of references/copies")
    original = [["red", "blue"], ["circle", "square"]]
    assigned = original
    shallow = copy.copy(original)
    deep = copy.deepcopy(original)
    show_states("Initial state:", original, assigned, shallow, deep)

    print("\nReference relationships:")
    print(f"  assigned is original: {assigned is original}")
    print(f"  shallow is original: {shallow is original}")
    print(f"  shallow[0] is original[0]: {shallow[0] is original[0]}")
    print(f"  deep[0] is original[0]: {deep[0] is original[0]}")
    print(
        "Assignment shares the whole object. A shallow copy has a new outer "
        "list but shares its inner lists. A deep copy recursively copies them."
    )

    print("\n2. Mutate the outer list")
    original.append(["triangle"])
    show_states(
        "After original.append(['triangle']):",
        original,
        assigned,
        shallow,
        deep,
    )
    print(
        "The assignment sees the appended item because it is the same outer "
        "list. The shallow and deep copies have separate outer lists."
    )

    print("\n3. Mutate an inner list")
    original[0].append("green")
    show_states(
        "After original[0].append('green'):",
        original,
        assigned,
        shallow,
        deep,
    )
    print(
        "The assignment and shallow copy see the inner-list change because "
        "they share that nested list. The deep copy has its own inner list."
    )

    print("\n4. Mutate the shallow copy's outer list")
    shallow.append(["hexagon"])
    show_states(
        "After shallow.append(['hexagon']):",
        original,
        assigned,
        shallow,
        deep,
    )
    print(
        "Adding to the shallow copy changes only its outer list; its nested "
        "lists still share references with original."
    )


if __name__ == "__main__":
    main()
