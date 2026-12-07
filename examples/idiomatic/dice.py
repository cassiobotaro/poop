"""
Dice

Rolls a pair of dice, deals a hand from a shuffled deck and picks a
winner, all through `Random`. Seeded, so every run prints the same lines.

Smalltalk:
    | random die deck |
    random := Random seed: 7.
    die := [(1 to: 6) atRandom: random].
    Transcript showCr: (die value + die value) printString.

    deck := (1 to: 10) asOrderedCollection.
    deck shuffleBy: random.
    Transcript showCr: (deck first: 3) printString.

    Transcript showCr: (#('ana' 'bia' 'caio') atRandom: random).
"""


class Table:
    def roll(self):
        return Random.randint(1, 6)

    def run(self):
        Random.seed(7)
        ("Dice: " + str(self.roll() + self.roll())).print()

        deck = list(range(1, 11))
        Random.shuffle(deck)
        ("Hand: " + str(deck.slice(0, 3))).print()

        ("Winner: " + Random.choice(["ana", "bia", "caio"])).print()


Table().run()
