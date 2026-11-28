import numpy as np
from scipy.spatial import distance

import cv2
import matplotlib.pyplot as plt

import os

import networkx as nx

# --- Helper Functions ---
def addRectangle(image, x0, y0, height, width):
    image[y0:y0+height, x0:x0+width, :] = 0
    return image

def addCircle(image, center_x, center_y, radius, colour=(0,0,0), thickness=-1):
    return cv2.circle(image, (center_x, center_y), radius, colour, thickness)

def addBorders(world, border_thickness=10):
    world[:, :border_thickness, :] = 0
    world[:border_thickness, :, :] = 0
    world[:, -border_thickness:, :] = 0
    world[-border_thickness:, :, :] = 0
    return world

# World creation
def createWorld(height, width):
    world = np.full((height, width, 3), 255, dtype=np.uint8)
    world = addBorders(world, border_thickness=10)
    world = addRectangle(world, x0=50, y0=100, height=100, width=30)
    world = addRectangle(world, x0=220, y0=50, height=30, width=60)
    world = addRectangle(world, x0=100, y0=220, height=60, width=40)
    world = addCircle(world, center_x=100, center_y=50, radius=15)
    world = addCircle(world, center_x=200, center_y=150, radius=30)
    return world

def createNarrowPassageWorld(height, width):
    world = np.full((height, width, 3), 255, dtype=np.uint8)
    world = addBorders(world)
    world = addRectangle(world, 50, 100, 100, 100)
    world = addRectangle(world, 220, 50, 80, 60)
    world = addRectangle(world, 100, 220, 60, 80)
    world = addCircle(world, 100, 50, 30)
    world = addCircle(world, 200, 150, 80)
    return world

# Collision checks
def is_free(x, y, world):
    h, w = world.shape[:2]
    if 0 <= x < w and 0 <= y < h:
        return (world[y, x] == [255,255,255]).all()
    return False


def is_collision_free(p1, p2, world):
    line = np.linspace(p1, p2, num=100, dtype=int)
    for y, x in line:
        if not is_free(x, y, world):
            return False
    return True

# Sampling & Graph Construction
def getFreeSpaces(world):
    return np.array(np.where((world == [255,255,255]).all(axis=2))).T


def connect_to_graph(G, node, samples, k, world):
    dists = distance.cdist([node], samples)[0]
    for j in np.argsort(dists):
        if len(G[node]) >= k:
            break
        neighbor = tuple(samples[j])
        if node != neighbor and is_collision_free(node, neighbor, world):
            G.add_edge(node, neighbor, weight=np.linalg.norm(np.array(node)-np.array(neighbor)))


def build_prm(world, start, goal, num_samples=400, k=10):
    # Initialize Graph
    G = nx.Graph()

    # Sample points
    free_spaces = getFreeSpaces(world)
    idx = np.random.choice(len(free_spaces), size=min(num_samples, len(free_spaces)), replace=False)
    samples = [tuple(s) for s in free_spaces[idx]]
    G.add_nodes_from(samples)

    # Connect samples
    for p1 in samples:
        dists = distance.cdist([p1], samples)[0]
        for j in np.argsort(dists)[1:k+1]:
            p2 = samples[j]
            if is_collision_free(p1, p2, world):
                G.add_edge(p1, p2, weight=np.linalg.norm(np.array(p1)-np.array(p2)))

    # Add start and goal
    start_xy = tuple(map(int, start))
    goal_xy  = tuple(map(int, goal))
    G.add_node(start_xy)
    G.add_node(goal_xy)
    connect_to_graph(G, start_xy, samples, k, world)
    connect_to_graph(G, goal_xy, samples, k, world)

    try:
        path = nx.shortest_path(G, source=start_xy, target=goal_xy, weight='weight')
    except nx.NetworkXNoPath:
        path = None

    return samples, G, path


# Visualization
def visualize_sampling(world, samples, start, goal, save_path=None):
    img = world.copy()
    for s in samples:
        cv2.circle(img, (s[1], s[0]), 2, (0,0,255), -1)
    cv2.circle(img, (start[1], start[0]), 5, (255,0,0), -1)
    cv2.circle(img, (goal[1], goal[0]), 5, (0,255,0), -1)
    plt.figure(figsize=(6,6)); plt.imshow(img); plt.axis('off')
    if save_path: plt.savefig(save_path, dpi=300)
    plt.show()


def visualize_connections(world, G, save_path=None):
    img = world.copy()
    for u, v in G.edges():
        cv2.line(img, (u[1], u[0]), (v[1], v[0]), (200,200,200), 1)
    for node in G.nodes():
        cv2.circle(img, (node[1], node[0]), 2, (0,0,255), -1)
    plt.figure(figsize=(6,6)); plt.imshow(img); plt.axis('off')
    if save_path: plt.savefig(save_path, dpi=300)
    plt.show()


def visualize_path(world, G, path, save_path=None):
    if path is None:
        print("No path to visualize.")
        return
    img = world.copy()
    # draw underlying roadmap
    for u, v in G.edges():
        cv2.line(img, (u[1], u[0]), (v[1], v[0]), (200,200,200), 1)
    # draw path
    for i in range(len(path)-1):
        u, v = path[i], path[i+1]
        cv2.line(img, (u[1],u[0]), (v[1],v[0]), (0,0,255), 2)
    cv2.circle(img, (path[0][1], path[0][0]), 5, (255,0,0), -1)
    cv2.circle(img, (path[-1][1], path[-1][0]), 5, (0,255,0), -1)
    plt.figure(figsize=(6,6)); plt.imshow(img); plt.axis('off')
    if save_path: plt.savefig(save_path, dpi=300)
    plt.show()



# --- Example Usage ---
def main():
    output_dir = './prm/'
    os.makedirs(output_dir, exist_ok=True)

    start = (15, 15)
    goal  = (250, 250)

    world = createWorld(300, 300)
    samples, G, path = build_prm(world, start, goal, num_samples=100, k=10)
    visualize_sampling(world, samples, start, goal, save_path=os.path.join(output_dir, 'step1_samples.png'))
    visualize_connections(world, G, save_path=os.path.join(output_dir, 'step2_connections.png'))
    visualize_path(world, G, path, save_path=os.path.join(output_dir, 'step3_path.png'))

    world2 = createNarrowPassageWorld(300, 300)
    samples2, G2, path2 = build_prm(world2, start, goal, num_samples=100, k=50)
    visualize_sampling(world2, samples2, start, goal, save_path=os.path.join(output_dir, 'step1_samples_np.png'))
    visualize_connections(world2, G2, save_path=os.path.join(output_dir, 'step2_connections_np.png'))
    visualize_path(world2, G2, path2, save_path=os.path.join(output_dir, 'step3_path_np.png'))

if __name__ == '__main__':
    main()
