"""Explore object identity (is) and value equality (==) in Python."""


def main() -> None:
    print("1. One object, two names")
    first_name = ["Ada", "Lin"]
    second_name = first_name
    print(f"first_name: {first_name}")
    print(f"second_name: {second_name}")
    print(f"id(first_name): {id(first_name)}")
    print(f"id(second_name): {id(second_name)}")
    print(f"first_name is second_name: {first_name is second_name}")
    print(f"first_name == second_name: {first_name == second_name}")

    print("\n2. Different objects, equal values")
    first_copy = ["Ada", "Lin"]
    second_copy = list(first_copy)
    print(f"id(first_copy): {id(first_copy)}")
    print(f"id(second_copy): {id(second_copy)}")
    print(f"first_copy is second_copy: {first_copy is second_copy}")
    print(f"first_copy == second_copy: {first_copy == second_copy}")

    print("\n3. What the operators mean")
    print("id(object) reports an identity value for that object's lifetime.")
    print("'left is right' asks whether both names refer to the same object.")
    print("'left == right' asks whether the objects compare as equal in value.")
    print("Use == for ordinary value comparisons and is for identity checks.")

    print("\n4. A reliable identity check for None")
    result = None
    if result is None:
        print("result is None: no result was provided.")
    else:
        print(f"result contains a value: {result!r}")

    print("\n5. Do not rely on interning")
    print(
        "Python may reuse some immutable objects as an implementation detail. "
        "That behavior is not a substitute for value comparison."
    )
    print("Compare values with ==; do not infer identity from integer or string values.")


if __name__ == "__main__":
    main()
