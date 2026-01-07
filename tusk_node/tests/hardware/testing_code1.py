"""
def dfs(graph, start, end, visited=None, path=None):
    if visited is None:
        visited = set()
    if path is None:
        path = []
    
    visited.add(start)
    path.append(start)

    if start == end:
        return path

    for neighbor in graph[start]:
        if neighbor not in visited:
            new_path = dfs(graph, neighbor, end, visited, path)
            if new_path:
                return new_path

    path.pop()
    return None

# Example undirected graph represented as an adjacency dictionary
graph = {
    'A': ['B', 'C'],
    'B': ['A', 'D'],
    'C': ['A', 'E'],
    'D': ['B'],
    'E': ['C', 'F'],
    'F': ['E']
}

start_node = 'A'
end_node = 'F'

path = dfs(graph, start_node, end_node)
if path:
    print(f"Path from {start_node} to {end_node}: {path}")
else:
    print(f"No path found between {start_node} and {end_node}.")
"""


def dfs(graph, start, end, visited=None, path=None):
    if visited is None:
        visited = set()
    if path is None:
        path = []

    visited.add(start)
    path.append(start)

    if start == end:
        return path

    for neighbor in graph[start]:
        if neighbor not in visited:
            new_path = dfs(graph, neighbor, end, visited, path)
            if new_path:
                return new_path

    path.pop()
    return None


# Example undirected graph represented as an adjacency dictionary
graph = {
    "A": ["B", "C"],
    "B": ["A", "D"],
    "C": ["A", "E"],
    "D": ["B"],
    "E": ["C", "F"],
    "F": ["E"],
}

start_node = "A"
end_node = "E"

path = dfs(graph, start_node, end_node)
if path:
    print(f"Path from {start_node} to {end_node}: {path}")
else:
    print(f"No path found between {start_node} and {end_node}.")
