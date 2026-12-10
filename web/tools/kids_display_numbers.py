"""Official display numbers, separate from existing relative game/source keys.
The lower row is always 1..6, and the ring increases anticlockwise to 14.
"""


def display_number(hole, upper=False):
    """Zero-based relative ring slot -> fixed display number."""
    return (hole + 7 * int(upper)) % 14 + 1


def opening_numbers(nodes):
    """First seat below; rotate 7 slots for a second-seat learner."""
    for path, node in nodes.items():
        node['displayPath'] = [display_number(int(digit)-1, nodes[path[:i]]['seat'] == 2)
                               for i, digit in enumerate(path)]
        node['displayWins'] = [display_number(h-1, node['seat'] == 2) for h in node['wins']]
    return nodes


def tip_numbers(q, nodes):
    """The question's mover is below, including historical paths."""
    q['displayWins'] = [display_number(h) for h in q['wins']]
    if 'bad' in q:
        q['displayBad'] = display_number(q['bad'])
    if 'path' in q:
        node = nodes[q['path']]
        q['displayPath'] = [display_number(n-1, node['seat'] == 2) for n in node['displayPath']]
    return q
