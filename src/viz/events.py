"""
Phase 6 - Visualization Engine

Common fields:
type: Event name.
frontier_size: Current frontier size.
nodes_expanded: Number of expanded nodes.
g: Actual cost, when relevant.
h: Estimated remaining cost, when relevant.

Event fields:
pick_cell: cell, candidates, strategy
try: cell, digit, depth
place: cell, digit, depth
dead_end: cell, reason, culprits
backtrack: cell, digit, to_depth
goal: no extra fields
"""



def create_base_event(event_type, frontier_size, nodes_expanded, g=None, h=None):

    event = {
        "type": event_type,
        "frontier_size": frontier_size,
        "nodes_expanded": nodes_expanded
    }

    if g is not None:
        event["g"] = g

    if h is not None:
        event["h"] = h

    return event


# اختيار ال cell
def build_pick_cell(cell, candidates, strategy,
                    frontier_size, nodes_expanded, g=None, h=None):

    event = create_base_event(
        "pick_cell", frontier_size, nodes_expanded, g, h
    )

    event["cell"] = cell
    event["candidates"] = candidates
    event["strategy"] = strategy

    return event


# بجرب الرقم
def build_try(cell, digit, depth,
                frontier_size, nodes_expanded, g=None, h=None):

    event = create_base_event(
        "try", frontier_size, nodes_expanded, g, h
    )

    event["cell"] = cell
    event["digit"] = digit
    event["depth"] = depth

    return event


# وضع الرقم
def build_place(cell, digit, depth,
                frontier_size, nodes_expanded, g=None, h=None):

    event = create_base_event(
        "place", frontier_size, nodes_expanded, g, h
    )

    event["cell"] = cell
    event["digit"] = digit
    event["depth"] = depth

    return event


# موصلتش لحل
def build_dead_end(cell, reason, culprits,
                    frontier_size, nodes_expanded, g=None, h=None):

    event = create_base_event(
        "dead_end", frontier_size, nodes_expanded, g, h
    )

    event["cell"] = cell
    event["reason"] = reason
    event["culprits"] = culprits

    return event


# تراجع
def build_backtrack(cell, digit, to_depth,
                    frontier_size, nodes_expanded, g=None, h=None):

    event = create_base_event(
        "backtrack", frontier_size, nodes_expanded, g, h
    )

    event["cell"] = cell
    event["digit"] = digit
    event["to_depth"] = to_depth

    return event


# وصلت لحل
def build_goal(frontier_size, nodes_expanded, g=None, h=None):

    return create_base_event(
        "goal", frontier_size, nodes_expanded, g, h
    )