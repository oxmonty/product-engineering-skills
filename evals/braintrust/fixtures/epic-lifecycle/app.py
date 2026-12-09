import argparse

from greeting import render_greeting
from signature import render_signature


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--locale", default="en")
    parser.add_argument("--team", default="")
    args = parser.parse_args()
    words = args.name.split()
    print(render_greeting(words[0] if words else "", args.locale))
    print(render_signature(args.team))


if __name__ == "__main__":
    main()
