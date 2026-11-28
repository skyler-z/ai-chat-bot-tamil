#!/usr/bin/env python3
"""Simple Python calculator with basic operations and input validation."""

import sys


def add(x, y):
    """Return the sum of x and y."""
    return x + y


def subtract(x, y):
    """Return the difference of x and y."""
    return x - y


def multiply(x, y):
    """Return the product of x and y."""
    return x * y


def divide(x, y):
    """Return the quotient of x and y, with division-by-zero protection."""
    if y == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return x / y


def get_number(prompt):
    """Prompt the user for a number and validate the input."""
    while True:
        value = input(prompt)
        try:
            return float(value)
        except ValueError:
            print("Invalid input. Please enter a valid number.")


def get_choice():
    """Prompt the user for a menu choice and validate the input."""
    while True:
        choice = input("Enter choice (1/2/3/4/q): ")
        if choice in ('1', '2', '3', '4', 'q', 'Q'):
            return choice
        print("Invalid choice. Please enter 1, 2, 3, 4, or q to quit.")


def main():
    """Run the interactive calculator menu."""
    print("Simple Python Calculator")
    print("========================")
    print("1. Add")
    print("2. Subtract")
    print("3. Multiply")
    print("4. Divide")
    print("q. Quit")

    while True:
        choice = get_choice()

        if choice == 'q':
            print("Goodbye!")
            sys.exit(0)

        if choice in ('1', '2', '3', '4'):
            num1 = get_number("Enter first number: ")
            num2 = get_number("Enter second number: ")

            try:
                if choice == '1':
                    result = add(num1, num2)
                    print(f"{num1} + {num2} = {result}")
                elif choice == '2':
                    result = subtract(num1, num2)
                    print(f"{num1} - {num2} = {result}")
                elif choice == '3':
                    result = multiply(num1, num2)
                    print(f"{num1} * {num2} = {result}")
                elif choice == '4':
                    result = divide(num1, num2)
                    print(f"{num1} / {num2} = {result}")
            except ZeroDivisionError as e:
                print(f"Error: {e}")

        print()  # Blank line for readability


if __name__ == "__main__":
    main()