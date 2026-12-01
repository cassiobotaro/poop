# Spec Delta

## ADDED Requirements

### Requirement: An assignment to a property is refused in POOP's words
Assigning to a `@property` of an object SHALL be refused, by the plain
assignment and by `set_attr` alike, with a sentence that names the class and
the property and offers no construct a program cannot write.

#### Scenario: The plain assignment
- **WHEN** a class `A` defines `@property` over `def p(self): return 1` and a program runs `a = A()` and then `a.p = 5`
- **THEN** an `AttributeError` is raised reading `A computes #p — it cannot be assigned; change the state it is computed from`

#### Scenario: set_attr answers the same
- **WHEN** a program runs `A().set_attr("p", 5)` on the same class
- **THEN** an `AttributeError` is raised reading `A computes #p — it cannot be assigned; change the state it is computed from`

#### Scenario: Other state is still assigned
- **WHEN** a program runs `a = A()`, `a.count = 5` and then `a.count.print()` on the same class
- **THEN** the output is `5`
