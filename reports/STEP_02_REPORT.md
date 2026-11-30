# Step 02 — Mutable vs Immutable Objects, Identity, and Copying

## Concepts learned

- Python variables are names bound to objects.
- Mutable objects can change their contents after creation.
- Immutable objects cannot have their value changed in place.
- `id()` reports an object's identity during its lifetime.
- `is` checks whether two names refer to the same object.
- `==` checks whether two objects compare as equal in value.
- Assignment creates another reference; it does not copy an object.
- A shallow copy duplicates the outer container but keeps references to its
  contained objects.
- A deep copy recursively copies nested objects.

## Mutable and immutable objects

Common mutable built-in types include:

- `list`
- `dict`
- `set`

Common immutable built-in types include:

- `int`
- `float`
- `str`
- `tuple`

When two variables refer to the same mutable object, a mutation through either
name is visible through both. Assigning a new value to one variable changes
that variable's binding; it does not alter the previous immutable object or
other names referring to it.

A tuple is immutable as a container, but it can contain a reference to a
mutable object. That inner object may still be changed.

## Identity vs equality

- `id(value)` returns an identity value for the object's lifetime.
- `left is right` is true when both names refer to the same object.
- `left == right` is true when the objects compare equal in value.
- Use `==` for ordinary value comparisons.
- Use `is` for identity checks, especially `value is None`.

Do not rely on Python reusing integer or string objects. Interning and reuse
are implementation details, not a way to compare values.

## Assignment vs copying

`second = first` binds another name to the same object. It does not create an
independent list, dictionary, or nested structure.

Copying creates a new object (or structure), depending on the copy operation.
The `copy` module provides `copy.copy()` for shallow copying and
`copy.deepcopy()` for recursive copying.

## Shallow copy vs deep copy

- `copy.copy(container)` creates a new outer container.
- Objects referenced inside that outer container are still shared.
- `copy.deepcopy(container)` recursively copies nested objects where possible.
- A shallow copy is often sufficient for flat containers of immutable values.
- A deep copy is useful when nested mutable values must be independent.

Deep copying can be more expensive and may not be suitable for every object.
Choose the copy behavior that matches the data and intended ownership.

## Common mistakes

1. Treating assignment as if it made a copy.
2. Assuming a shallow copy also copies nested lists or dictionaries.
3. Using `is` to compare strings, numbers, or other values.
4. Assuming two equal objects must be the same object.
5. Assuming two names for one mutable object are independent.
6. Expecting an immutable variable name to be permanently tied to one value.
7. Forgetting that an immutable tuple may contain a mutable object.
8. Relying on implementation details such as interning.

## My observations

### Experiment that was most surprising

______________________________________________________________________________

### What happened when I mutated a shared list?

______________________________________________________________________________

### How did my shallow copy behave differently from my deep copy?

______________________________________________________________________________

### Example from my own code where copying could prevent a bug

______________________________________________________________________________

## Review questions

1. What does it mean for a Python object to be mutable?
2. Which of `list`, `dict`, `set`, `int`, `float`, `str`, and `tuple` are
   mutable?
3. What happens when two variables refer to the same list and one variable
   appends an item?
4. Does assigning a new integer value modify the original integer object?
5. What does `id()` tell you about an object?
6. How do `is` and `==` differ?
7. Why is `value is None` preferred for checking against `None`?
8. What does a shallow copy copy, and what can remain shared?
9. How does a deep copy differ from a shallow copy for nested lists?
10. Why should code avoid relying on integer or string interning?
