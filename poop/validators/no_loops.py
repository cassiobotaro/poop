import ast

from poop.validators._node import NodeValidator


class NoLoopsValidator(NodeValidator):
    messages = {
        ast.For: "for loops are forbidden — use col.do(block) instead",
        ast.While: "while loops are forbidden — use (lambda: cond).while_true(lambda: body) or (lambda: cond).while_false(lambda: body) instead",
        # Reachable at module level (ast.parse accepts it there) and inside
        # an `async def`, where no_async reports the root cause first.
        ast.AsyncFor: "async for loops are forbidden — use stream.do(lambda x: …).await_() or Async.for_each(stream, lambda x: …).await_()",
    }
