
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from scipy.ndimage import gaussian_filter

# Parameters
size = 100
n_points = 20
max_iterations = 100

alpha = 1.0       # obstacle avoidance weight
beta = 1.0        # smoothness weight
lr = 0.2
epsilon = 1e-2

num_obstacles = 20
obstacle_radius_range = (20, 30)

start = np.array([10, 10])
goal = np.array([90, 90])


# Generate spaced obstacles
def generate_evenly_spread_obstacles(n, radius_range, size):
    grid_side = int(np.ceil(np.sqrt(n)))
    cell_size = size // grid_side
    obstacles = []

    for i in range(n):
        row = i // grid_side
        col = i % grid_side

        cx = np.clip(
            col * cell_size
            + np.random.randint(
                cell_size // 4,
                3 * cell_size // 4
            ),
            5,
            size - 5
        )

        cy = np.clip(
            row * cell_size
            + np.random.randint(
                cell_size // 4,
                3 * cell_size // 4
            ),
            5,
            size - 5
        )

        r = np.random.randint(*radius_range)
        obstacles.append((cx, cy, r))

    return obstacles


obstacles = generate_evenly_spread_obstacles(
    num_obstacles,
    obstacle_radius_range,
    size
)


# Potential field
def obstacle_potential_field(size, obstacles):
    grid = np.zeros((size, size))

    for cx, cy, r in obstacles:
        for x in range(size):
            for y in range(size):
                dist = np.sqrt(
                    (x - cx)**2 + (y - cy)**2
                )

                if dist < r:
                    grid[y, x] += (r - dist)**2

    return gaussian_filter(grid, sigma=1.5)


potential_field = obstacle_potential_field(size, obstacles)
gy, gx = np.gradient(potential_field)


# Initial trajectory
trajectory = np.linspace(start, goal, n_points)


# Smoothness via finite differences on velocities
# (central differences)
def compute_smoothness_gradient(traj):
    grad = np.zeros_like(traj)

    for i in range(1, len(traj) - 1):
        grad[i] = (
            2 * traj[i]
            - traj[i - 1]
            - traj[i + 1]
        )

    return grad


# Obstacle gradient
def compute_obstacle_gradient(traj):
    grad = np.zeros_like(traj)

    for i in range(1, len(traj) - 1):
        x, y = int(traj[i][0]), int(traj[i][1])

        if 0 <= x < size and 0 <= y < size:
            grad[i][0] = gx[y, x]
            grad[i][1] = gy[y, x]

    return grad


# CHOMP update
def chomp_update(traj, alpha, beta, lr):
    obstacle_grad = compute_obstacle_gradient(traj)
    smooth_grad = compute_smoothness_gradient(traj)

    total_grad = (
        alpha * obstacle_grad
        + beta * smooth_grad
    )

    # Normalize gradient to prevent explosion
    norm = np.linalg.norm(total_grad)

    if norm > 1e-6:
        total_grad = total_grad / norm

    traj -= lr * total_grad

    # Keep start and goal fixed
    traj[0] = start
    traj[-1] = goal

    return traj


# Plot setup
fig, ax = plt.subplots(figsize=(6, 6))

# Heatmap of potential field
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

# Trajectory line
line, = ax.plot(
    [],
    [],
    '-',
    color='cyan'
)

# Start and goal markers
ax.plot(
    start[0],
    start[1],
    'go',
    label='Start'
)

ax.plot(
    goal[0],
    goal[1],
    'ro',
    label='Goal'
)

ax.legend()


# For early stopping
prev_traj = trajectory.copy()
ani = None


def animate(i):
    global trajectory, prev_traj, ani

    trajectory[:] = chomp_update(
        trajectory,
        alpha,
        beta,
        lr
    )

    line.set_data(
        trajectory[:, 0],
        trajectory[:, 1]
    )

    if np.linalg.norm(trajectory - prev_traj) < epsilon:
        print(f"Converged at iteration {i}")
        ani.event_source.stop()

    prev_traj = trajectory.copy()

    return line,


ani = FuncAnimation(
    fig,
    animate,
    frames=max_iterations,
    interval=100,
    blit=True
)

plt.show()
