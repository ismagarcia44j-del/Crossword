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