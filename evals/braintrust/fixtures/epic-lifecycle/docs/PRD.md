# Greeting CLI

## Greeting CLI

The CLI takes a name and optional locale and team arguments. It greets the first whitespace-separated word of the supplied name. A blank name falls back to `friend`.

The greeting module trims the name. Match the locale case-insensitively using its language before the first hyphen. English uses `Hello`, Spanish uses `Hola`, and French uses `Bonjour`. Unknown locales use English. Format the greeting as the salutation, a comma and space, the name, and an exclamation point.

The signature module trims leading and trailing whitespace and collapses internal whitespace. If the team is blank, use `Orbit`. Print `Regards, <team>.` on the line after the greeting.
