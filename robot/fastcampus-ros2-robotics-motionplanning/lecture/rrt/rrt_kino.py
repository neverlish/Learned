import numpy as np
import cv2
import matplotlib.pyplot as plt
import os
import shutil

# --- Prepare output directory for snapshots ---
output_dir = './rrt_kino/'
if os.path.exists(output_dir):
    shutil.rmtree(output_dir)
os.makedirs(output_dir, exist_ok=True)

# --- World setup utilities ---

def add_rectangle(image, x, y, h, w):
    image[y:y+h, x:x+w] = 0
    return image

def add_circle(image, cx, cy, r, col=(0,0,0)):
    return cv2.circle(image, (cx, cy), r, col, -1)

def add_borders(img, t=5):
    img[:t, :] = 0
    img[-t:, :] = 0
    img[:, :t] = 0
    img[:, -t:] = 0
    return img

def create_world(H, W, start, goal):
    world = np.ones((H, W, 3), dtype=np.uint8) * 255
    world = add_borders(world, t=10)
    # obstacles
    world = add_rectangle(world,50,100,100,30)
    world = add_rectangle(world,220,50,30,60)
    world = add_rectangle(world,100,220,60,40)
    world = add_circle(world,100,50,15)
    world = add_circle(world,200,150,30)
    # start/goal markers
    world = add_circle(world, *start[:2], 5, (255,0,0))  # blue
    world = add_circle(world, *goal[:2], 5, (0,255,0))   # green
    return world

# --- Kinodynamic RRT implementation ---

class Node:
    def __init__(self, x, y, theta, parent=None):
        self.x = x
        self.y = y
        self.theta = theta
        self.parent = parent
        self.path = []  # discrete trajectory segment


def steer(from_node, control, L, dt, steps=10):
    # bicycle model integration
    v, delta = control
    path = []
    x, y, th = from_node.x, from_node.y, from_node.theta
    for _ in range(steps):
        x += v * np.cos(th) * dt
        y += v * np.sin(th) * dt
        th += v/L * np.tan(delta) * dt
        path.append((x, y, th))
    new_node = Node(x, y, th, parent=from_node)
    new_node.path = path
    return new_node


def collision(path, world_img):
    for (x, y, _) in path:
        ix, iy = int(x), int(y)
        if ix < 0 or ix >= world_img.shape[1] or iy < 0 or iy >= world_img.shape[0]:
            return True
        if (world_img[iy, ix] == [0, 0, 0]).all():
            return True
    return False


def kinodynamic_rrt(world, start, goal, L, max_steer, v_range, dt,
                     max_iter=2000, goal_tol=10, goal_bias=0.2):
    tree = [Node(*start)]
    frame_count = 0
    for i in range(max_iter):
        # --- sample with goal bias ---
        if np.random.rand() < goal_bias:
            sx, sy, stheta = goal
        else:
            sx = np.random.uniform(0, world.shape[1])
            sy = np.random.uniform(0, world.shape[0])
            stheta = np.random.uniform(-np.pi, np.pi)
        # --- nearest neighbor ---
        dists = [np.hypot(n.x - sx, n.y - sy) for n in tree]
        nn = tree[np.argmin(dists)]
        # --- compute control towards sample ---
        desired_theta = np.arctan2(sy - nn.y, sx - nn.x)
        # shortest angle difference
        alpha = (desired_theta - nn.theta + np.pi) % (2*np.pi) - np.pi
        delta = np.clip(alpha, -max_steer, max_steer)
        v = np.random.uniform(0, v_range[1])
        new_node = steer(nn, (v, delta), L, dt)
        # --- collision checking ---
        if collision(new_node.path, world):
            continue
        # --- add to tree ---
        tree.append(new_node)
        # --- snapshot drawing ---
        vis = world.copy()
        for n in tree:
            if n.parent:
                cv2.line(vis,
                         (int(n.parent.x), int(n.parent.y)),
                         (int(n.x), int(n.y)),
                         (255,0,0), 1)
        for (x, y, _) in new_node.path:
            cv2.circle(vis, (int(x), int(y)), 1, (0,0,255), -1)
        cv2.imwrite(f"{output_dir}/frame_{frame_count:04d}.png", vis)
        frame_count += 1
        # --- goal check ---
        if np.hypot(new_node.x - goal[0], new_node.y - goal[1]) < goal_tol:
            print(f"Goal reached in {i} iterations")
            return new_node, tree
    print("Failed to reach goal within iteration limit")
    return None, tree

# --- Visualization and execution ---

if __name__ == "__main__":
    # parameters
    L = 15
    dt = 0.1
    max_steer = np.deg2rad(30)
    v_range = (0.0, 5.0)
    start = (15, 15, 0)
    goal = (250, 250, 0)
    world = create_world(300, 300, start, goal)

    goal_node, tree = kinodynamic_rrt(world, start, goal,
                                      L, max_steer, v_range, dt,
                                      max_iter=2000, goal_tol=10, goal_bias=0.2)

    # final draw
    vis = world.copy()
    for n in tree:
        if n.parent:
            cv2.line(vis,
                     (int(n.parent.x), int(n.parent.y)),
                     (int(n.x), int(n.y)),
                     (255,0,0), 1)
    if goal_node:
        for (x, y, _) in goal_node.path:
            cv2.circle(vis, (int(x), int(y)), 1, (0,0,255), -1)
    plt.imshow(vis[:,:,::-1])
    plt.axis('off')
    plt.show()
