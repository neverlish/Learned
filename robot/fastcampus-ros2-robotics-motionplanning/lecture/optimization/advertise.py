import numpy as np
from scipy.optimize import minimize

# Objective function (we use negative sign to convert maximization to minimization)
# The goal is to maximize the total advertising effect across two channels
def objective(vars):
    x, y = vars
    return - (30 * np.log(1 + x) + 20 * np.log(1 + y))  # diminishing returns modeled with log

# Constraint: total budget should not exceed $10,000
constraints = ({
    'type': 'ineq',
    'fun': lambda vars: 10000 - (vars[0] + vars[1])  # x + y ≤ 10000
})

# Bounds: channel 1 needs at least $1000, channel 2 needs at least $2000
bounds = [(1000, None), (2000, None)]

# Initial guess: starting point for optimization
x0 = [3000, 3000]

# Run the optimization using Sequential Least Squares Programming (SLSQP)
res = minimize(objective, x0, method='SLSQP', bounds=bounds, constraints=constraints)

# Print the optimal budget allocation and estimated total effect
print("Optimal Budget Allocation:")
print(f" - Channel 1: ${res.x[0]:.2f}")
print(f" - Channel 2: ${res.x[1]:.2f}")
print(f" - Estimated Total Advertising Effect: {-res.fun:.2f}")
