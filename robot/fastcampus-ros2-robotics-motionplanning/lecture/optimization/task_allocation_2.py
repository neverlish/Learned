from gurobipy import Model, GRB
import matplotlib.pyplot as plt

# Task info: task_id -> duration
tasks = {
    'A': 3,
    'B': 2,
    'C': 4,
    'D': 3,
    'E': 2,
    'F': 1
}

# Precedence constraints: (before, after)
precedence = [('A', 'D'), ('B', 'E'), ('C', 'F')]

robots = ['R1', 'R2', 'R3']

model = Model("Scheduling_with_Gantt")

# Variables
start = {t: model.addVar(vtype=GRB.CONTINUOUS, name=f"start_{t}") for t in tasks}
end = {t: model.addVar(vtype=GRB.CONTINUOUS, name=f"end_{t}") for t in tasks}
x = {(t, r): model.addVar(vtype=GRB.BINARY, name=f"x_{t}_{r}") for t in tasks for r in robots}

# Calculate end time
for t in tasks:
    model.addConstr(end[t] == start[t] + tasks[t])

# Each task must be assigned to exactly one robot
for t in tasks:
    model.addConstr(sum(x[t, r] for r in robots) == 1)

# No overlapping tasks on the same robot (disjunctive constraint using big-M)
M = 1000
for r in robots:
    for t1 in tasks:
        for t2 in tasks:
            if t1 != t2:
                y = model.addVar(vtype=GRB.BINARY)  # binary variable to determine order
                model.addConstr(start[t1] + tasks[t1] <= start[t2] + M * (1 - y) + M * (1 - x[t1, r]) + M * (1 - x[t2, r]))
                model.addConstr(start[t2] + tasks[t2] <= start[t1] + M * y + M * (1 - x[t1, r]) + M * (1 - x[t2, r]))

# Precedence constraints
for before, after in precedence:
    model.addConstr(end[before] <= start[after])

# Makespan variable
makespan = model.addVar(vtype=GRB.CONTINUOUS, name="makespan")
for t in tasks:
    model.addConstr(makespan >= end[t])

# Objective: minimize makespan
model.setObjective(makespan, GRB.MINIMIZE)
model.optimize()

# Print result
print(f"\nMakespan: {makespan.X:.2f}")
for t in tasks:
    assigned_robot = next(r for r in robots if x[t, r].X > 0.5)
    print(f"Task {t} → {assigned_robot}, Start: {start[t].X:.2f}, End: {end[t].X:.2f}")

# Gantt Chart
fig, ax = plt.subplots(figsize=(10, 5))
colors = {'R1': 'skyblue', 'R2': 'lightgreen', 'R3': 'salmon'}
yticks = []

for i, r in enumerate(robots):
    yticks.append(i)
    for t in tasks:
        if x[t, r].X > 0.5:
            s = start[t].X
            d = tasks[t]
            ax.barh(i, d, left=s, color=colors[r], edgecolor='black')
            ax.text(s + d / 2 - 0.3, i, t, va='center', ha='center', fontsize=10)

ax.set_yticks(yticks)
ax.set_yticklabels(robots)
ax.set_xlabel("Time")
ax.set_title("Task Assignment Gantt Chart")
plt.grid(True, axis='x', linestyle='--')
plt.tight_layout()
plt.show()
