# test_generate.py
from crossword import Crossword, Variable
from generate import CrosswordCreator

def test_enforce_node_consistency(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"
    structure.write_text("___\n_##\n")   # ACROSS (0,0) length 3, DOWN (0,0) length 2
    words.write_text("cat\ndog\nbird\na\nto\nno\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)
    creator.enforce_node_consistency()

    across = Variable(0, 0, Variable.ACROSS, 3)
    down = Variable(0, 0, Variable.DOWN, 2)

    assert creator.domains == {
        across: {"CAT", "DOG"},
        down: {"TO", "NO"},
    }
    assert crossword.words == {"CAT", "DOG", "BIRD", "A", "TO", "NO"}  # vocabulary untouched

def test_revise(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"
    structure.write_text("___\n#_#\n___\n")
    words.write_text("cat\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)

    a1 = Variable(0, 0, Variable.ACROSS, 3)
    a2 = Variable(2, 0, Variable.ACROSS, 3)
    d = Variable(0, 1, Variable.DOWN, 3)

    # a1 and d overlap at (1, 0): a1[1] must equal d[0]
    creator.domains[a1] = {"CAT", "DOG"}
    creator.domains[d] = {"APE", "ARC", "ZIP"}
    creator.domains[a2] = {"BIT"}

    # 1. A revision is made: "DOG" has no partner in d
    assert creator.revise(a1, d) is True
    assert creator.domains[a1] == {"CAT"}
    assert creator.domains[d] == {"APE", "ARC", "ZIP"}   # y untouched

    # 2. Same call again: nothing to remove
    assert creator.revise(a1, d) is False
    assert creator.domains[a1] == {"CAT"}

    # 3. No overlap between a1 and a2
    assert creator.revise(a1, a2) is False
    assert creator.domains[a1] == {"CAT"}

def test_ac3(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"
    structure.write_text("___\n#_#\n___\n")
    words.write_text("cat\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)

    a1 = Variable(0, 0, Variable.ACROSS, 3)
    a2 = Variable(2, 0, Variable.ACROSS, 3)
    d = Variable(0, 1, Variable.DOWN, 3)
    # Overlaps: a1[1] == d[0] and a2[1] == d[2]

    # 1. arcs=None, with propagation
    creator.domains[a1] = {"CAT", "DOG"}
    creator.domains[d] = {"APE", "ZIP"}
    creator.domains[a2] = {"BEE", "TPT"}
    assert creator.ac3() is True
    assert creator.domains == {a1: {"CAT"}, d: {"APE"}, a2: {"BEE"}}

    # 2. arcs given: only that arc is processed, and the caller's list is untouched
    creator.domains[a1] = {"CAT", "DOG"}
    creator.domains[d] = {"APE", "ZIP"}
    creator.domains[a2] = {"BEE", "TPT"}
    arcs = [(a1, d)]
    assert creator.ac3(arcs) is True
    assert creator.domains == {a1: {"CAT"}, d: {"APE", "ZIP"}, a2: {"BEE", "TPT"}}
    assert arcs == [(a1, d)]

    # 3. a domain ends up empty
    creator.domains[a1] = {"DOG"}
    creator.domains[d] = {"APE"}
    creator.domains[a2] = {"BEE"}
    assert creator.ac3() is False   

def test_assignment_complete(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"

    structure.write_text("___\n#_#\n___\n")
    words.write_text("cat\ndog\nape\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)

    variables = crossword.variables

    # Case 1: Empty assignment
    assert creator.assignment_complete({}) is False

    # Case 2: Partial assignment
    partial_assignment = {
        next(iter(variables)): "CAT"
    }
    assert creator.assignment_complete(partial_assignment) is False

    # Case 3: Complete assignment
    complete_assignment = {
        variable: "CAT"
        for variable in variables
    }
    assert creator.assignment_complete(complete_assignment) is True

def test_consistent(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"
    structure.write_text("___\n#_#\n___\n")
    words.write_text("cat\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)

    a1 = Variable(0, 0, Variable.ACROSS, 3)
    a2 = Variable(2, 0, Variable.ACROSS, 3)
    d = Variable(0, 1, Variable.DOWN, 3)
    # Overlaps: a1[1] == d[0] and a2[1] == d[2]

    # Empty assignment
    assert creator.consistent({}) is True
    # Partial: neighbor d is unassigned, not a conflict
    assert creator.consistent({a1: "CAT"}) is True
    # Partial: a1 and a2 are both assigned, but d (their neighbor) is not
    assert creator.consistent({a1: "CAT", a2: "BEE"}) is True
    # Complete and valid
    assert creator.consistent({a1: "CAT", d: "APE", a2: "BEE"}) is True

    # Conflict at the overlap: a1[1] = "A", d[0] = "Z"
    assert creator.consistent({a1: "CAT", d: "ZIP"}) is False
    # Repeated word (a1 and a2 don't overlap, so only this rule rejects it)
    assert creator.consistent({a1: "CAT", a2: "CAT"}) is False
    # Wrong length (d is unassigned, so only this rule rejects it)
    assert creator.consistent({a1: "CA"}) is False

def test_order_domain_values(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"
    structure.write_text("___\n#_#\n___\n")
    words.write_text("cat\ndog\nbug\nape\narc\nzip\nbee\ntpt\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)

    a1 = Variable(0, 0, Variable.ACROSS, 3)
    a2 = Variable(2, 0, Variable.ACROSS, 3)
    d = Variable(0, 1, Variable.DOWN, 3)
    # Overlaps: a1[1] == d[0] and a2[1] == d[2]

    # 1. Basic ordering: CAT rules out 1 word of d (ZIP), DOG rules out both
    creator.domains[a1] = {"CAT", "DOG"}
    creator.domains[d] = {"APE", "ZIP"}
    assert creator.order_domain_values(a1, {}) == ["CAT", "DOG"]

    # 2. Sums over multiple unassigned neighbors:
    #    APE rules out 1 (TPT), ARC rules out both BEE and TPT
    creator.domains[d] = {"APE", "ARC"}
    creator.domains[a1] = {"CAT"}
    creator.domains[a2] = {"BEE", "TPT"}
    assert creator.order_domain_values(d, {}) == ["APE", "ARC"]

    # 3. Assigned neighbor ignored: a1 is in the assignment, so its domain
    #    ('DOG' would conflict with both) must not contribute to the counts
    creator.domains[a1] = {"DOG"}
    assert creator.order_domain_values(d, {a1: "DOG"}) == ["APE", "ARC"]

    # 4. Words that rule out nothing are still returned:
    #    CAT fits every word of d, DOG and BUG fit none
    creator.domains[a1] = {"CAT", "DOG", "BUG"}
    creator.domains[d] = {"APE", "ARC"}
    result = creator.order_domain_values(a1, {})
    assert len(result) == 3
    assert set(result) == {"CAT", "DOG", "BUG"}
    assert result[0] == "CAT"

def test_select_unassigned_variable(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"
    structure.write_text("___\n#_#\n___\n")
    words.write_text("cat\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)

    a1 = Variable(0, 0, Variable.ACROSS, 3)
    a2 = Variable(2, 0, Variable.ACROSS, 3)
    d = Variable(0, 1, Variable.DOWN, 3)
    # Degrees: d has 2 neighbors (a1, a2); a1 and a2 have 1 each

    # 1. Fewest values wins, even though d has the highest degree
    creator.domains[a1] = {"CAT"}
    creator.domains[d] = {"APE", "ZIP"}
    creator.domains[a2] = {"BEE", "TPT", "XYZ"}
    assert creator.select_unassigned_variable({}) == a1

    # 2. Assigned variables are excluded: a1 has the fewest values but is assigned
    creator.domains[d] = {"APE", "ZIP", "OWL"}
    creator.domains[a2] = {"BEE", "TPT"}
    assert creator.select_unassigned_variable({a1: "CAT"}) == a2

    # 3. Tie in values: the highest degree wins
    creator.domains[a1] = {"CAT", "DOG"}
    creator.domains[d] = {"APE", "ZIP"}
    creator.domains[a2] = {"BEE", "TPT"}
    assert creator.select_unassigned_variable({}) == d

def test_backtrack(tmp_path):
    structure = tmp_path / "structure.txt"
    words = tmp_path / "words.txt"
    structure.write_text("___\n#_#\n___\n")
    words.write_text("cat\nape\nbee\ndog\nzip\n")

    crossword = Crossword(str(structure), str(words))
    creator = CrosswordCreator(crossword)

    a1 = Variable(0, 0, Variable.ACROSS, 3)
    a2 = Variable(2, 0, Variable.ACROSS, 3)
    d = Variable(0, 1, Variable.DOWN, 3)
    # Overlaps: a1[1] == d[0] and a2[1] == d[2]

    # select_unassigned_variable is not implemented yet (raises
    # NotImplementedError), so stub it with "any unassigned variable"
    # to test backtrack on its own. Delete this once yours is written.
    creator.select_unassigned_variable = lambda assignment: next(
        v for v in crossword.variables if v not in assignment
    )

    # 1. Solvable from empty: with this vocabulary the only valid
    #    solution is CAT / APE / BEE, so the result is deterministic
    solution = creator.backtrack(dict())
    assert solution == {a1: "CAT", d: "APE", a2: "BEE"}
    assert creator.assignment_complete(solution) is True
    assert creator.consistent(solution) is True

    # 2. Solvable from a partial assignment
    partial = {a1: "CAT"}
    assert creator.backtrack(partial) == {a1: "CAT", d: "APE", a2: "BEE"}

    # 3. Unsolvable partial: no word of d starts with 'O' (a1 = DOG),
    #    so every value fails and the search must return None
    partial = {a1: "DOG"}
    assert creator.backtrack(partial) is None
    # a failed search must restore the assignment it was given (del on every path)
    assert partial == {a1: "DOG"}

    # 4. Unsolvable puzzle: a1 and d would both need ZIP (uniqueness) and
    #    their overlap letters disagree anyway ('I' vs 'Z')
    creator.domains[a1] = {"ZIP"}
    creator.domains[d] = {"ZIP"}
    creator.domains[a2] = {"ZIP"}
    assert creator.backtrack(dict()) is None