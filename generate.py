import sys, copy

from crossword import *
from collections import Counter

class CrosswordCreator():

    def __init__(self, crossword):
        """
        Create new CSP crossword generate.
        """
        self.crossword = crossword
        self.domains = {
            var: self.crossword.words.copy()
            for var in self.crossword.variables
        }

    def letter_grid(self, assignment):
        """
        Return 2D array representing a given assignment.
        """
        letters = [
            [None for _ in range(self.crossword.width)]
            for _ in range(self.crossword.height)
        ]
        for variable, word in assignment.items():
            direction = variable.direction
            for k in range(len(word)):
                i = variable.i + (k if direction == Variable.DOWN else 0)
                j = variable.j + (k if direction == Variable.ACROSS else 0)
                letters[i][j] = word[k]
        return letters

    def print(self, assignment):
        """
        Print crossword assignment to the terminal.
        """
        letters = self.letter_grid(assignment)
        for i in range(self.crossword.height):
            for j in range(self.crossword.width):
                if self.crossword.structure[i][j]:
                    print(letters[i][j] or " ", end="")
                else:
                    print("█", end="")
            print()

    def save(self, assignment, filename):
        """
        Save crossword assignment to an image file.
        """
        from PIL import Image, ImageDraw, ImageFont
        cell_size = 100
        cell_border = 2
        interior_size = cell_size - 2 * cell_border
        letters = self.letter_grid(assignment)

        # Create a blank canvas
        img = Image.new(
            "RGBA",
            (self.crossword.width * cell_size,
             self.crossword.height * cell_size),
            "black"
        )
        font = ImageFont.truetype("assets/fonts/OpenSans-Regular.ttf", 80)
        draw = ImageDraw.Draw(img)

        for i in range(self.crossword.height):
            for j in range(self.crossword.width):

                rect = [
                    (j * cell_size + cell_border,
                     i * cell_size + cell_border),
                    ((j + 1) * cell_size - cell_border,
                     (i + 1) * cell_size - cell_border)
                ]
                if self.crossword.structure[i][j]:
                    draw.rectangle(rect, fill="white")
                    if letters[i][j]:
                        _, _, w, h = draw.textbbox((0, 0), letters[i][j], font=font)
                        draw.text(
                            (rect[0][0] + ((interior_size - w) / 2),
                             rect[0][1] + ((interior_size - h) / 2) - 10),
                            letters[i][j], fill="black", font=font
                        )

        img.save(filename)

    def solve(self):
        """
        Enforce node and arc consistency, and then solve the CSP.
        """
        self.enforce_node_consistency()
        self.ac3()
        return self.backtrack(dict())

    def enforce_node_consistency(self):
        """
        Update `self.domains` such that each variable is node-consistent.
        (Remove any values that are inconsistent with a variable's unary
         constraints; in this case, the length of the word.)
        """
        # All the values that are not the same key length delete it.
        # Iterate on the dict, key,values 
        for obj in self.domains:
            self.domains [obj] = {word for word in self.domains [obj] if len(word) == obj.length}

    def revise(self, x, y):
        """
        Make variable `x` arc consistent with variable `y`.
        To do so, remove values from `self.domains[x]` for which there is no
        possible corresponding value for `y` in `self.domains[y]`.

        Return True if a revision was made to the domain of `x`; return
        False if no revision was made.
        """
        revised = False
        if (overlap := self.crossword.overlaps[(x,y)]) is not None:
            for xword in copy.copy(self.domains[x]):
                if not any(xword[overlap[0]] == yword[overlap[1]] for yword in self.domains[y]):
                    self.domains[x].remove(xword)
                    revised = True
            return revised
        else:
            return False

    def ac3(self, arcs=None):
        """
        Update `self.domains` such that each variable is arc consistent.
        If `arcs` is None, begin with initial list of all arcs in the problem.
        Otherwise, use `arcs` as the initial list of arcs to make consistent.

        Return True if arc consistency is enforced and no domains are empty;
        return False if one or more domains end up empty.
        """
        
        if arcs is None:
            arcs = {arc for arc,overlap in self.crossword.overlaps.items() if overlap is not None}

        arcs = set(arcs)

        while arcs:
            x,y = arcs.pop()
            if self.revise(x,y):
                if len(self.domains[x]) == 0:
                    return False
                x_neighbors = self.crossword.neighbors(x) - {y}
                for z in x_neighbors:
                    arcs.add((z,x))
        return True
        
    def assignment_complete(self, assignment):
        """
        Return True if `assignment` is complete (i.e., assigns a value to each
        crossword variable); return False otherwise.
        """
        return all(v in assignment for v in self.crossword.variables)
    
    def consistent(self, assignment):
        """
        Return True if `assignment` is consistent (i.e., words fit in crossword
        puzzle without conflicting characters); return False otherwise.
        """
        unrepeated_words = len(set(assignment.values()))
        assignment_words = len(assignment.values())
        
        if unrepeated_words != assignment_words:
            # ALL VALUES DISTINCT
            return False
        
        if any(var.length != len(wor) for var, wor in assignment.items()):
        # EVERY VALUE HAS THE CORRECT LENGTH
            return False
        
        for x in assignment:
        # Who is my neighbor?
            x_neighbors = self.crossword.neighbors(x)
            # Where is the overlap with him?
            for y in x_neighbors:
                if y not in assignment:
                    continue 
                x_index, y_index = self.crossword.overlaps[(x,y)]
                if not assignment[x][x_index] == assignment[y][y_index]:
                # conflicts between neighbors
                    return False
        return True

    def order_domain_values(self, var, assignment):
        """
        Return a list of values in the domain of `var`, in order by
        the number of values they rule out for neighboring variables.
        The first value in the list, for example, should be the one
        that rules out the fewest values among the neighbors of `var`.
        """

        ruleout_var_words= list()
        # Who is my neighbor?
        var_neighbors = self.crossword.neighbors(var)
        
        for xword in self.domains[var]:
            for y in var_neighbors:
                if y not in assignment:
                    # Where is the overlap with him?
                    var_index,y_index = self.crossword.overlaps[(var,y)]
                    for y_word in self.domains[y]:
                        if xword[var_index] != y_word[y_index]:
                            ruleout_var_words.append(xword)

        ruleout_var_words = Counter(ruleout_var_words)
        
        if len(self.domains[var])>len(ruleout_var_words):
            zero_rule_words = self.domains[var] - set(dict.fromkeys(ruleout_var_words))
            for w in zero_rule_words:
                ruleout_var_words [w] = 0
        
        ascendent_var_words = sorted(ruleout_var_words.items(), key = lambda k: k[1])
        return [word[0] for word in ascendent_var_words]
        
        """
        def rules_out(value):
        count = 0
        for neighbor in self.crossword.neighbors(var) - assignment.keys():
            i, j = self.crossword.overlaps[(var, neighbor)]
            count += sum(value[i] != word[j] for word in self.domains[neighbor])
        return count

        return sorted(self.domains[var], key=rules_out)
        """
                
    def select_unassigned_variable(self, assignment):
        """
        Return an unassigned variable not already part of `assignment`.
        Choose the variable with the minimum number of remaining values
        in its domain. If there is a tie, choose the variable with the highest
        degree. If there is a tie, any of the tied variables are acceptable
        return values.
        """
        unassigned_variables = [(var, len(self.domains[var])) for var in self.domains.keys() - assignment.keys()]
    
        def find_min_max(iterable, spec):
            """
            It returns the list of minimums, repeated or unique of them.
            """
            # function to reuse
            the_min = spec(iterable, key = lambda x : x[1])
            return {fit[0] : fit[1] for fit in iterable if fit[1] == the_min[1]}

        if len(num_values_minimums := find_min_max(unassigned_variables, min))>1:
            num_neighbors = [(var, len(self.crossword.neighbors(var))) for var in num_values_minimums]
            return list(find_min_max(num_neighbors, max))[0]
        else:
            return list(num_values_minimums)[0]
 
    def backtrack(self, assignment):
        """
        Using Backtracking Search, take as input a partial assignment for the
        crossword and return a complete assignment if possible to do so.

        `assignment` is a mapping from variables (keys) to words (values).

        If no assignment is possible, return None.
        """
        if self.assignment_complete(assignment):
            return assignment
        var = self.select_unassigned_variable(assignment)
        for val in self.order_domain_values(var, assignment):
            assignment[var] = val
            if self.consistent(assignment):
                result = self.backtrack(assignment)
                if result is not None:
                    return result
            del assignment[var]
        return None
    
def main():

    # Check usage
    if len(sys.argv) not in [3, 4]:
        sys.exit("Usage: python generate.py structure words [output]")

    # Parse command-line arguments
    structure = sys.argv[1]
    words = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) == 4 else None

    # Generate crossword
    crossword = Crossword(structure, words)
    creator = CrosswordCreator(crossword)
    assignment = creator.solve()

    # Print result
    if assignment is None:
        print("No solution.")
    else:
        creator.print(assignment)
        if output:
            creator.save(assignment, output)


if __name__ == "__main__":
    main()
