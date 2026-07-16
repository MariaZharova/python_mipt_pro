"""Utilities for finding the longest common substring."""


def longest_common_substring(first: str, second: str) -> str:
    """Return the longest substring present in both input strings.

    If several substrings have the same maximum length, the one that appears
    earliest in ``first`` is returned. An empty string is returned when either
    argument is empty or when the strings have no common characters.
    """
    if not isinstance(first, str) or not isinstance(second, str):
        raise TypeError("Both arguments must be strings")

    if not first or not second:
        return ""

    previous_row = [0] * (len(second) + 1)
    best_length = 0
    best_end = 0

    for first_index, first_char in enumerate(first, start=1):
        current_row = [0] * (len(second) + 1)
        for second_index, second_char in enumerate(second, start=1):
            if first_char == second_char:
                current_length = previous_row[second_index - 1] + 1
                current_row[second_index] = current_length
                current_start = first_index - current_length
                best_start = best_end - best_length

                if (
                    current_length > best_length
                    or (
                        current_length == best_length
                        and current_length > 0
                        and current_start < best_start
                    )
                ):
                    best_length = current_length
                    best_end = first_index
        previous_row = current_row

    return first[best_end - best_length:best_end]


if __name__ == "__main__":
    first_text = input("Введите первую строку: ")
    second_text = input("Введите вторую строку: ")
    result = longest_common_substring(first_text, second_text)
    print(f"Наибольшая общая подстрока: {result}")
