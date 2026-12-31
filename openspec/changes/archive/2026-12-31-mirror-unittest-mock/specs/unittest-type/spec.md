## ADDED Requirements

### Requirement: Unittest.mock answers mocks that record what they are sent
`Unittest.mock` SHALL hold Python's mocks, with its arguments, messages and
sentences. A mock SHALL answer every message `Object` does not, and those it
does when the spec's class writes its own. `Unittest.mock` SHALL refuse to be
instantiated.

#### Scenario: A call that was not made
- **WHEN** a mock `m` was sent `m.send(5)` and a program runs `m.send.assert_called_with(6)`
- **THEN** an `AssertionError` is raised reading `expected call not found.`, `Expected: send(6)` and `Actual: send(5)`, a line each

#### Scenario: A mock made after a class
- **WHEN** `Shop` has a method `price(self, item)` and a program runs `Unittest.mock.create_autospec(Shop)().price()`
- **THEN** a `TypeError` is raised reading `missing a required argument: 'item'`

#### Scenario: A mock is shown
- **WHEN** a program runs `Unittest.mock.Mock(name="pay").print()`
- **THEN** it prints `<Mock name='pay'>`

### Requirement: Unittest.mock.patch replaces and puts back
`Unittest.mock.patch` SHALL put a mock in place of a name of the program, an
attribute of its class or object, or a message of a mirrored module, and SHALL
put back what was there when the block ends, when `stop` is sent, or when the
test it was sent ends. It SHALL refuse what Python refuses.

#### Scenario: A message of a module
- **WHEN** a program runs `With(lambda: Unittest.mock.patch.object(Os, "getcwd", return_value="/x")).do(lambda _: Os.getcwd().print())`
- **THEN** it prints `/x`, and `Os.getcwd()` answers the working directory after it

#### Scenario: A name that is computed
- **WHEN** a program runs `Unittest.mock.patch.object(Os, "name", "nt").start()`
- **THEN** an `AttributeError` is raised reading `Os computes #name — it cannot be patched`

#### Scenario: A name the program does not hold
- **WHEN** a program runs `Unittest.mock.patch("__main__.gone").start()`
- **THEN** an `AttributeError` is raised reading `the program does not have the attribute 'gone'`
