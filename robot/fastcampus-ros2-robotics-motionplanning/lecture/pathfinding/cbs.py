import numpy as np
import heapq
import matplotlib.pyplot as plt
from matplotlib import animation

# --- Grid and environment setup ---
GRID_SIZE = (12, 12)

obstacles = {
    (4, 4), (4, 5), (5, 4), (5, 5),    # center block
    (2, 7), (3, 7), (4, 7),            # upper-left cluster
    (7, 2), (7, 3), (7, 4),            # lower-right cluster
    (10, 5), (10, 6), (10, 7),         # right cluster
    (5, 10), (6, 10), (7, 10)          # bottom cluster
}

starts = [(1, 1), (10, 10), (1, 10), (10, 1)]

goals = [
    (11, 11), # bottom-right corner
    (0, 0),    # top-left corner
    (11, 0),  # top-right corner
    (0, 11),  # bottom-left corner
]


def valid(pos):
    x, y = pos
    return (
        0 <= x < GRID_SIZE[0]
        and 0 <= y < GRID_SIZE[1]
        and (x, y) not in obstacles
    )

# --- Low-Level A* Search with constraints ---
def a_star(agent, constraints):
    start = starts[agent]
    goal = goals[agent]
    constraint_table = {(x, y, t) for (a, (x, y), t) in constraints if a == agent}
    
    def h(pos):
        return abs(pos[0] - goal[0]) + abs(pos[1] - goal[1])
    
    open_set = [(h(start), 0, start, [start])]
    closed_set = set()
    
    while open_set:
        f, g, pos, path = heapq.heappop(open_set)
        if (pos, g) in closed_set:
            continue
        closed_set.add((pos, g))
        if pos == goal:
            return path
        
        for dx, dy in [(0,1),(0,-1),(1,0),(-1,0),(0,0)]:
            nxt = (pos[0] + dx, pos[1] + dy)
            if not valid(nxt):
                continue
            t = g + 1
            if (nxt[0], nxt[1], t) in constraint_table:
                continue
            heapq.heappush(open_set, (g + 1 + h(nxt), g + 1, nxt, path + [nxt]))
    return None

# --- CBS Setup ---
class Node:
    def __init__(self, constraints, paths):
        self.constraints = constraints
        self.paths = paths
        self.cost = sum(len(p) for p in paths)
    def __lt__(self, other):
        return self.cost < other.cost

def detect_conflict(paths):
    num_agents = len(paths)
    max_time = max(len(p) for p in paths)
    for t in range(max_time):
        for i in range(num_agents):
            for j in range(i+1, num_agents):
                pi = paths[i][t] if t < len(paths[i]) else paths[i][-1]
                pj = paths[j][t] if t < len(paths[j]) else paths[j][-1]
                if pi == pj:
                    return {'type':'vertex','time':t,'loc':pi,'a1':i,'a2':j}
                ni = paths[i][t+1] if t+1 < len(paths[i]) else paths[i][-1]
                nj = paths[j][t+1] if t+1 < len(paths[j]) else paths[j][-1]
                if pi == nj and pj == ni:
                    return {'type':'edge','time':t+1,'loc':(pi,ni),'a1':i,'a2':j}
    return None

def cbs():
    root_paths = [a_star(i, []) for i in range(len(starts))]
    root = Node([], root_paths)
    open_set = [root]
    heapq.heapify(open_set)
    while open_set:
        node = heapq.heappop(open_set)
        conflict = detect_conflict(node.paths)
        if not conflict:
            return node.paths
        for agent in (conflict['a1'], conflict['a2']):
            new_constraints = list(node.constraints)
            if conflict['type'] == 'vertex':
                new_constraints.append((agent, conflict['loc'], conflict['time']))
            else:
                c_from, c_to = conflict['loc']
                new_constraints += [(agent, c_from, conflict['time']-1),
                                    (agent, c_to, conflict['time'])]
            new_paths = node.paths.copy()
            path = a_star(agent, new_constraints)
            if path is not None:
                new_paths[agent] = path
                heapq.heappush(open_set, Node(new_constraints, new_paths))
    return None

paths = cbs()

# --- Visualization with Colored Traces ---
colors = ['r', 'g', 'b', 'm']
fig, ax = plt.subplots(figsize=(6,6))
ax.set_xlim(0, GRID_SIZE[0])
ax.set_ylim(0, GRID_SIZE[1])
ax.set_xticks(np.arange(GRID_SIZE[0]+1))
ax.set_yticks(np.arange(GRID_SIZE[1]+1))
ax.grid(True)
ax.set_aspect('equal')

# Draw obstacles
for (x, y) in obstacles:
    ax.add_patch(plt.Rectangle((x, y), 1, 1, color='k'))

# Initialize agent circles and trail lines
agent_circles = []
trail_lines = []
for i, start in enumerate(starts):
    circ = plt.Circle((start[0]+0.5, start[1]+0.5), 0.3, color=colors[i])
    agent_circles.append(circ)
    ax.add_patch(circ)
    line, = ax.plot([], [], color=colors[i], linewidth=2)
    trail_lines.append(line)

max_steps = max(len(p) for p in paths)

def init():
    for line in trail_lines:
        line.set_data([], [])
    return agent_circles + trail_lines

def update(frame):
    artists = []
    for i, circ in enumerate(agent_circles):
        path = paths[i]
        pos = path[frame] if frame < len(path) else path[-1]
        circ.center = (pos[0]+0.5, pos[1]+0.5)
        artists.append(circ)
        # Update trail line
        xdata, ydata = trail_lines[i].get_data()
        xdata = list(xdata) + [pos[0]+0.5]
        ydata = list(ydata) + [pos[1]+0.5]
        trail_lines[i].set_data(xdata, ydata)
        artists.append(trail_lines[i])
    return artists

ani = animation.FuncAnimation(
    fig, update, frames=max_steps, init_func=init,
    interval=500, blit=True, repeat=False
)

plt.show()
