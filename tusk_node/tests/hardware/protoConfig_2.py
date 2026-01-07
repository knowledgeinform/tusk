# Proto Config 2 is a pretend configuration whose aim is to
# test multiple manifolds and syringes

Manifold = {"M1": 10, "M2": 62}
# Valves = (
#     ( ('A1',201),('A2',201),('A3',801),('A4',201) ),
#     ( ('A5',201),('A6',201),('A7',801),('A8',201) )
# )
# Ports = (
#     ('Air','A3'), #A1
#     ('OPEN', 'A3'), #A2
#     ('A7', 'P3', None, None, None, None, 'A7', 'P5'), #A3
#     ('OPEN', 'CLOSE'), #A4
#     ('A7', 'A7'), #A5
#     ('A7', 'A7'), #A6
#     ('A8', 'H2O', None, 'P4', None, None, 'P2', None), #A7
#     ('OPEN', 'dna') #A8
# )
Valves = (
    (("A1", 201), ("A2", 201), None, ("A4", 201)),
    (("A5", 201), ("A6", 201), ("A7", 801), ("A8", 201)),
)
Ports = (
    ("Air", "A3"),  # A1
    ("OPEN", "A3"),  # A2
    None,  # ('A7', 'P3', None, None, None, None, 'A7', 'P5'), #A3
    ("OPEN", "CLOSE"),  # A4
    ("A7", "A7"),  # A5
    ("A7", "A7"),  # A6
    ("A8", "H2O", None, "P4", None, None, "P2", None),  # A7
    ("OPEN", "dna"),  # A8
)
Syringe = {"S1": 103, "S2": 38}
SyringeValveConnection = {"S1": "A1", "S2": "A5"}
