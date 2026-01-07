oc_valve = [("A2", "Open"), ("A4", "Close"), ("A6", "close"), ("Steve", "why tho?")]
mva = {"M1": ("A1", "A2", "A3", "A4"), "M2": (None, "Steve", "A6")}

listupl_convert = [
    (
        valve_alias,
        (
            1
            if valve_state.upper() == "OPEN"
            else 3 if valve_state.upper() == "CLOSE" else valve_state.upper()
        ),
    )
    for valve_alias, valve_state in oc_valve
]

dict_MVS = {}


for key, val in mva.items():
    valveState = []
    for i in val:
        matchCheck = False
        for j in listupl_convert:
            if i != None:
                if i.upper() == j[0].upper():
                    valveState.append(j[1])
                    matchCheck = True

        if matchCheck == False:
            valveState.append(0)

    # Append 0 even if the port on the manifold is not populated
    while len(valveState) < 4:
        valveState.append(0)

    dict_MVS[key] = tuple(valveState)

print(dict_MVS)
