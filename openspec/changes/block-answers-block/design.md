# Design

## Context

`Object.__init_subclass__` cloaks a class from its `name=` keyword (ADR 14):
`__module__` becomes `builtins`, `__name__` and `__qualname__` the name, and
the class's own functions are renamed with it. `Block` and `_MethodBlock`
pass `name="function"`.

## Goals / Non-Goals

**Goals:** one name for a block wherever a program reads one.

**Non-Goals:** see `proposal.md`, *Out of scope*.

## Decisions

### 1. The cloak is `block` — ADR 92

ADR 92 records why `block` wins over `function`. The change is the two
`name=` keywords; every sentence that names a block's class reads the cloak,
so none is edited by hand.

## Risks / Trade-offs

- A refusal on a block's own message now names `block.while_true()` where it
  named `function.while_true()`. Both are POOP's spelling of the receiver, and
  the new one is the name the program reads elsewhere.
