from gurobipy import Model, GRB
import matplotlib.pyplot as plt

# Define tasks: task ID and required duration
tasks = {
    'A': 3,
    'B': 2,
    'C': 4,
    'D': 1
}

# Define available robots
robots = ['R1', 'R2']

# Create the optimization model
model = Model("Task_Scheduling")

# Binary variables: x[task, robot] = 1 if the robot is assigned to the task
x = {(t, r): model.addVar(vtype=GRB.BINARY, name=f"x_{t}_{r}") for t in tasks for r in robots}

# Continuous variables: total time spent by each robot
time = {r: model.addVar(vtype=GRB.CONTINUOUS, name=f"time_{r}") for r in robots}

# Constraint 1: Each task must be assigned to exactly one robot
for t in tasks:
    model.addConstr(sum(x[t, r] for r in robots) == 1)

# Constraint 2: Calculate total time for each robot based on assigned tasks
for r in robots:
    model.addConstr(time[r] == sum(tasks[t] * x[t, r] for t in tasks))

# Define makespan variable (maximum completion time across all robots)
makespan = model.addVar(vtype=GRB.CONTINUOUS, name="makespan")

# Constraint: makespan must be greater than or equal to each robot's total time
for r in robots:
    model.addConstr(makespan >= time[r])

# Objective: minimize the makespan (i.e., balance the workload)
model.setObjective(makespan, GRB.MINIMIZE)

# Run the optimization
model.optimize()

# Print results
print("\nTask assignment result:")
assignment = {r: [] for r in robots}
for t in tasks:
    for r in robots:
        if x[t, r].X > 0.5:
            assignment[r].append(t)
            print(f" - Task {t} → {r}")

print(f"\nMinimum Makespan: {makespan.X:.2f}")

# Gantt Chart visualization
colors = ['skyblue', 'lightgreen', 'salmon', 'plum']
task_colors = {t: colors[i % len(colors)] for i, t in enumerate(tasks)}

fig, ax = plt.subplots(figsize=(8, 4))
yticks = []
ylabels = []
bar_height = 0.4

# Compute Gantt blocks
for i, r in enumerate(robots):
    current_time = 0
    yticks.append(i)
    ylabels.append(r)
    for t in assignment[r]:
        duration = tasks[t]
        ax.barh(i, duration, left=current_time, height=bar_height,
                color=task_colors[t], edgecolor='black', label=t if i == 0 else "")
        ax.text(current_time + duration / 2 - 0.2, i, t, va='center', ha='center', fontsize=10)
        current_time += duration

ax.set_yticks(yticks)
ax.set_yticklabels(ylabels)
ax.set_xlabel("Time")
ax.set_title("Task Assignment Gantt Chart")
ax.grid(True, axis='x', linestyle='--', alpha=0.6)

# Only show legend once
handles, labels = ax.get_legend_handles_labels()
by_label = dict(zip(labels, handles))
ax.legend(by_label.values(), by_label.keys(), loc='lower right')

plt.tight_layout()
plt.show()
