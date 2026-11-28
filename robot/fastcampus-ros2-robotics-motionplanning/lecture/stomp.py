import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# --- Parameters ---
size = 100
n_points = 30
n_iterations = 50
noise_scale = 2.0
n_samples = 10
num_obstacles = 20
obstacle_radius_range = (10, 20)

start = np.array([10, 10])
goal = np.array([90, 90])


# --- Randomize Obstacles ---
def generate_evenly_spread_obstacles(n, radius_range, size):
    grid_side = int(np.ceil(np.sqrt(n)))
    cell_size = size // grid_side
    obstacles = []

    count = 0
    for i in range(grid_side):
        for j in range(grid_side):
            if count >= n:
                break

            # Define the center of the current cell
            cell_x = i * cell_size + cell_size // 2
            cell_y = j * cell_size + cell_size // 2

            # Random offset within the cell
            offset_x = np.random.randint(
                -cell_size // 4, cell_size // 4
            )
            offset_y = np.random.randint(
                -cell_size // 4, cell_size // 4
            )

            cx = np.clip(
                cell_x + offset_x,
                radius_range[1],
                size - radius_range[1]
            )
            cy = np.clip(
                cell_y + offset_y,
                radius_range[1],
                size - radius_range[1]
            )
            r = np.random.randint(*radius_range)

            obstacles.append((cx, cy, r))
            count += 1

    return obstacles


obstacles = generate_evenly_spread_obstacles(
    num_obstacles, obstacle_radius_range, size
)


# --- Generate Potential Field ---
def obstacle_potential_field(size, obstacles):
    grid = np.zeros((size, size))

    for cx, cy, r in obstacles:
        for x in range(size):
            for y in range(size):
                dist = np.sqrt((x - cx)**2 + (y - cy)**2)
                if dist < r:
                    grid[y, x] += (r - dist)**2

    return grid


potential_field = obstacle_potential_field(size, obstacles)


# --- Initial Trajectory ---
trajectory = np.linspace(start, goal, n_points)


# --- STOMP-like Update ---
def update_trajectory(traj, potential_field):
    new_traj = traj.copy()

    for i in range(1, len(traj) - 1):  # skip endpoints
        samples = []
        costs = []

        for _ in range(n_samples):
            noise = np.random.randn(2) * noise_scale
            candidate = np.clip(traj[i] + noise, 0, size - 1)
            cost = potential_field[
                int(candidate[1]), int(candidate[0])
            ]
            samples.append(candidate)
            costs.append(cost)

        weights = np.exp(-np.array(costs))
        weights /= np.sum(weights)

        new_traj[i] = np.sum(
            [w * s for w, s in zip(weights, samples)],
            axis=0
        )

    return smooth_trajectory(new_traj)


# --- Trajectory Smoothing (Moving Average) ---
def smooth_trajectory(traj, window=3):
    smoothed = traj.copy()

    for i in range(1, len(traj) - 1):
        smoothed[i] = (
            traj[i - 1] + traj[i] + traj[i + 1]
        ) / 3

    return smoothed


# --- Animation Setup ---
fig, ax = plt.subplots(figsize=(6, 6))
ax.set_title("STOMP Trajectory Optimization")

img = ax.imshow(
    potential_field,
    cmap='YlOrRd',
    origin='lower'
)

# Contour lines of the gradient field
contours = ax.contour(
    potential_field,
    levels=20,
    cmap='gray',
    linewidths=0.7,
    alpha=0.7
)

line, = ax.plot([], [], 'o-', color='cyan')
start_dot = ax.plot(
    start[0], start[1], 'go', label='Start'
)[0]
goal_dot = ax.plot(
    goal[0], goal[1], 'ro', label='Goal'
)[0]
ax.legend()


# --- Animation Update Function ---
def animate(frame):
    global trajectory

    trajectory[:] = update_trajectory(
        trajectory, potential_field
    )
    line.set_data(trajectory[:, 0], trajectory[:, 1])

    return line,


# --- Run Animation ---
ani = FuncAnimation(
    fig,
    animate,
    frames=n_iterations,
    interval=200,
    blit=True
)

plt.show()
