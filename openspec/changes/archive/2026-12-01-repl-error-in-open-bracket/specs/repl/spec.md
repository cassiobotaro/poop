# Spec Delta

## MODIFIED Requirements

### Requirement: A syntax error at the prompt points where a file's does
A syntax error in an input entered at the prompt SHALL be reported with the
sentence, the line and the caret the same text gets when it is run from a
file, unless the prompt's own report points further into the input, by line
and then by column, in which case the prompt's report SHALL be shown. An
input a file's parser accepts and the prompt refuses SHALL keep the prompt's
own report.

#### Scenario: A mistake at the end of the input
- **WHEN** `x = 1 +` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax`, the line `  1 | x = 1 +` and a caret under the column after the `+`, as `poop -c 'x = 1 +'` shows it

#### Scenario: A hinted mistake at the end of the input
- **WHEN** `x.print().` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax — a statement ends with its line; drop the period`, the line `  1 | x.print().` and a caret under the column after the period

#### Scenario: A missing colon
- **WHEN** `if x` is entered at the prompt
- **THEN** stderr holds `poop: expected ':'`, the line `  1 | if x` and a caret under the column after the `x`

#### Scenario: A mistake before a comment
- **WHEN** `x = 1 + # c` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax`, the line `  1 | x = 1 + # c` and a caret under the `#`

#### Scenario: A mistake on a later line of the input
- **WHEN** `class A:` and then `    x = 1 +` are entered at the prompt
- **THEN** stderr holds `poop: invalid syntax`, the second line under the number `2` and a caret under the column after the `+`

#### Scenario: A mistake in the middle of the line
- **WHEN** `x print` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax — if print is a message, write obj.print()`, the line `  1 | x print` and a caret under the `p`, as it did before

#### Scenario: An input a file's parser accepts
- **WHEN** `return` is entered at the prompt
- **THEN** stderr holds `poop: 'return' outside function` and the line `  1 | return`, with no caret

#### Scenario: A mistake inside a bracket that is still open
- **WHEN** `c.if_true_if_false(` and then `    lambda: x print,` are entered at the prompt
- **THEN** stderr holds `poop: invalid syntax. Perhaps you forgot a comma? — or, if print is a message, write obj.print()`, the line `  2 |     lambda: x print,` and a caret under the `x`

#### Scenario: An unhinted mistake inside a bracket that is still open
- **WHEN** `xs = [` and then `    1 2,` are entered at the prompt
- **THEN** stderr holds `poop: invalid syntax. Perhaps you forgot a comma?`, the line `  2 |     1 2,` and a caret under the `1`

#### Scenario: A bracket left open with nothing after the mistake
- **WHEN** `c.if_true(` and then `    lambda: x print` are entered at the prompt
- **THEN** stderr holds `poop: '(' was never closed`, the line `  1 | c.if_true(` and a caret under the `(`

#### Scenario: A statement after a class body with no blank line
- **WHEN** `class A:`, then `    pass` and then `x.at(0) = 3` with no indentation are entered at the prompt
- **THEN** stderr holds `poop: cannot assign to the answer of a message — to change an element, write obj.at_put(key, value)`, the line `  3 | x.at(0) = 3` and a caret under the `x`
