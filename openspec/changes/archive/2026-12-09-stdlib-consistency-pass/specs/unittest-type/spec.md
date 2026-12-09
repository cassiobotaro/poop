## ADDED Requirements

### Requirement: skip, skipIf, skipUnless and expectedFailure are sent the test
`skip(reason)`, `skipIf(condition, reason)` and `skipUnless(condition,
reason)` SHALL answer a block that, sent a test, answers it marked skipped, and,
sent a `TestCase` class, answers the class with every test skipped.
`expectedFailure(test)` SHALL answer the test marked as expected to fail. The
runner SHALL report each as Python's does.

#### Scenario: A skipped test
- **WHEN** a test case holds `test_a = Unittest.skip("later")(lambda self: self.fail())` and the program runs `Unittest.main(verbosity=2)`
- **THEN** standard error holds `test_a (T.test_a) ... skipped 'later'`

#### Scenario: An expected failure
- **WHEN** a test case holds `test_b = Unittest.expectedFailure(lambda self: self.fail())` and the program runs `Unittest.main(verbosity=2)`
- **THEN** standard error holds `test_b (T.test_b) ... expected failure`

#### Scenario: A reason of another kind
- **WHEN** a program runs `Unittest.skip(5)`
- **THEN** a `TypeError` is raised reading `#skip's reason must be a str, got an int`
