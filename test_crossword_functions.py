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