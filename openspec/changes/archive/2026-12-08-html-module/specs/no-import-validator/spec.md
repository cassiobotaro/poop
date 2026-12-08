## ADDED Requirements

### Requirement: Importing html names Html
The validator SHALL refuse an import of `html`, of a submodule of it or of a
name from it, with a sentence that names `Html`, and the sentence for any
other import SHALL list `Html` among the injected names.

#### Scenario: import html
- **WHEN** a program contains `import html`
- **THEN** validation fails with `import is forbidden — html is already in scope as Html, as in Html.escape("<b>")`

#### Scenario: import html.parser
- **WHEN** a program contains `import html.parser`
- **THEN** validation fails with `import is forbidden — html is already in scope as Html, as in Html.escape("<b>")`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Html` among the injected names
