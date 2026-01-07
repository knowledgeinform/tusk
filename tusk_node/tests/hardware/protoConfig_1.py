# Proto Config 1 is the configuration of the current set up (diagram on OGRE-6 Jira issue)

Manifold = {"m1": 10}
Valves = ((("A1", 201), ("A2", 201), ("A3", 801), ("A4", 201)),)
Ports = (
    ("Air", "A3"),  # A1
    ("OPEN", "CLOSE"),  # A2
    (None, "H2O", None, "P4", None, None, "P2", None),  # A3
    ("OPEN", "CLOSE"),  # A4
)
Syringe = {"S1": 103}
SyringeValveConnection = {"s1": "A1"}
