"""Explore how mutable and immutable objects behave in Python.

Run this file directly. Each numbered demonstration is independent.
"""


def main() -> None:
    print("1. Mutable objects: lists, dictionaries, and sets")
    print("A mutable object can be changed without replacing the object itself.")

    scores = [10, 20]
    scores_alias = scores
    print(f"Before the change: scores={scores}, scores_alias={scores_alias}")
    scores.append(30)
    print(f"After scores.append(30): scores={scores}, scores_alias={scores_alias}")
    print(f"Same list object? {scores is scores_alias}")

    profile = {"name": "Mina", "active": True}
    profile_alias = profile
    profile["active"] = False
    print(
        "Dictionary update through profile: "
        f"profile={profile}, profile_alias={profile_alias}"
    )

    permissions = {"read", "write"}
    permissions_alias = permissions
    permissions.add("share")
    print(
        "Set update through permissions: "
        f"permissions={permissions}, permissions_alias={permissions_alias}"
    )

    print("\n2. Immutable objects: int, float, str, and tuple")
    print(
        "An immutable object's value cannot be changed in place. "
        "An assignment can instead make a variable refer to another object."
    )

    count = 1000
    count_alias = count
    old_count_id = id(count)
    count += 1
    print(
        f"After count += 1: count={count}, count_alias={count_alias}, "
        f"old object still held by alias? {id(count_alias) == old_count_id}"
    )
    print(f"count and count_alias now refer to the same object? {count is count_alias}")

    temperature = 18.5
    temperature = temperature + 0.5
    print(f"Float reassignment: temperature={temperature}")

    greeting = "hello"
    greeting_alias = greeting
    greeting = greeting + "!"
    print(
        "String reassignment: "
        f"greeting={greeting!r}, greeting_alias={greeting_alias!r}"
    )

    coordinates = (3, 7)
    coordinates_alias = coordinates
    coordinates = (coordinates[0], coordinates[1] + 1)
    print(
        "Tuple reassignment: "
        f"coordinates={coordinates}, coordinates_alias={coordinates_alias}"
    )

    print("\n3. An immutable tuple can still refer to a mutable object")
    print(
        "Tuple membership cannot be replaced in place, but an object stored "
        "inside the tuple may itself be mutable."
    )
    tags = ["python"]
    record = ("lesson", tags)
    tags.append("internals")
    print(f"After changing the inner list: record={record}")
    print("The tuple still refers to the same list; the list itself was changed.")


if __name__ == "__main__":
    main()
