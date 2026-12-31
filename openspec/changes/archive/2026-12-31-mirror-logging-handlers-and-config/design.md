# Design

The decisions and their consequences are ADRs 359 and 360. This file keeps what
is specific to the change.

## 1. One module for the classes, one for the module

`Logging.handlers` extends `Logging.Handler`, and `Logging` holds
`Logging.handlers`. The classes move to `logging_base.py`, so neither file
imports the other in a circle.

## 2. Python's configurator, with the program's classes

`_Configurator` extends Python's `DictConfigurator`. A class of the program
goes in as a native class whose call builds the program's object and answers
the handler it wraps, since Python asks which kind of handler a class is before
it calls it.

## 3. The names of the running program

`Pickle` already found a program's classes on the stack. The search moves to
`_scope.py`, and the configuration uses it too.
