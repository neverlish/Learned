from gurobipy import Model, GRB, quicksum

# Course information: (course_name, (start_time, end_time))
courses = {
    'math': (9, 11),
    'physics': (10, 12),
    'cs': (13, 15),
    'english': (11, 13),
    'design': (15, 17),
    'history': (9, 10)
}

# Create the Gurobi optimization model
model = Model("Course_Scheduling")

# Binary decision variables: 1 if the course is selected, 0 otherwise
x = {c: model.addVar(vtype=GRB.BINARY, name=f"take_{c}") for c in courses}

# Add constraints: Courses with overlapping times cannot be taken together
for c1 in courses:
    for c2 in courses:
        if c1 != c2:
            s1, e1 = courses[c1]
            s2, e2 = courses[c2]
            # Check if time intervals overlap
            if not (e1 <= s2 or e2 <= s1):
                model.addConstr(x[c1] + x[c2] <= 1)

# Objective: Maximize the number of courses taken
model.setObjective(quicksum(x[c] for c in courses), GRB.MAXIMIZE)

# Solve the optimization model
model.optimize()

# Print selected courses
print("\n✅ Selected courses:")
for c in courses:
    if x[c].X > 0.5:
        print(f" - {c} ({courses[c][0]}:00 ~ {courses[c][1]}:00)")
