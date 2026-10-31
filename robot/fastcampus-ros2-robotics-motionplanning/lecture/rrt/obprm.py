import numpy as np
import cv2
import matplotlib.pyplot as plt
from scipy.spatial import distance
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

# --- World Generation ---
def createNarrowPassageWorld(height, width):
    world = np.full((height, width, 3), 255, dtype=np.uint8)
    world = addBorders(world)
    world = addRectangle(world, 50, 100, 100, 100)
    world = addRectangle(world, 220, 50, 80, 60)
    world = addRectangle(world, 100, 220, 60, 80)
    world = addCircle(world, 100, 50, 30)
    world = addCircle(world, 200, 150, 80)
    return world

# --- OB-PRM Core ---
def getObstaclePoints(world):
    return np.column_stack(np.where((world == [0,0,0]).all(axis=2)))


def is_free(x, y, world):
    h, w = world.shape[:2]
    if 0 <= x < w and 0 <= y < h:
        return (world[y, x] == [255,255,255]).all()
    return False


def obstacle_based_sampling(world, num_samples=400, num_obstacle_points=300, bias_radius=10):
    num_obstacle_points = min(num_samples, num_obstacle_points)
    obstacle_pts = getObstaclePoints(world)
    bias_samples = []
    count = 0
    while count < num_obstacle_points:
        idx = np.random.randint(len(obstacle_pts))
        y, x = obstacle_pts[idx]
        dx, dy = np.random.randint(-bias_radius, bias_radius+1, size=2)
        nx_, ny_ = x + dx, y + dy
        if is_free(nx_, ny_, world):
            bias_samples.append((nx_, ny_))
            count += 1

    free_pts = np.column_stack(np.where((world == [255,255,255]).all(axis=2)))
    num_uniform = max(0, num_samples - len(bias_samples))
    rand_indices = np.random.choice(len(free_pts), size=num_uniform, replace=False)
    uniform_samples = [(x, y) for y, x in free_pts[rand_indices]]
    return bias_samples + uniform_samples


def is_collision_free(p1, p2, world):
    line = np.linspace(p1, p2, num=100, dtype=int)
    for x, y in line:
        if not is_free(x, y, world):
            return False
    return True


def connect_to_graph(G, node, samples, k, world):
    dists = distance.cdist([node], samples)[0]
    for j in np.argsort(dists):
        if len(G[node]) >= k:
            break
        nbr = tuple(samples[j])
        if node != nbr and is_collision_free(node, nbr, world):
            G.add_edge(node, nbr, weight=np.linalg.norm(np.array(node)-np.array(nbr)))


def build_obprm(world, start, goal, num_samples=400, k=10):
    start_xy = tuple(map(int, start))
    goal_xy  = tuple(map(int, goal))
    samples = obstacle_based_sampling(world, num_samples, num_obstacle_points=300, bias_radius=10)

    G = nx.Graph()
    G.add_nodes_from(samples)
    # connect samples
    for p1 in samples:
        dists = distance.cdist([p1], samples)[0]
        for j in np.argsort(dists)[1:k+1]:
            p2 = samples[j]
            if is_collision_free(p1, p2, world):
                G.add_edge(tuple(p1), tuple(p2), weight=np.linalg.norm(np.array(p1)-np.array(p2)))
    # add start/goal
    G.add_node(start_xy)
    G.add_node(goal_xy)
    connect_to_graph(G, start_xy, samples, k, world)
    connect_to_graph(G, goal_xy, samples, k, world)
    # find path
    try:
        path = nx.shortest_path(G, source=start_xy, target=goal_xy, weight='weight')
    except nx.NetworkXNoPath:
        path = None
    return samples, G, path

# --- Visualization ---
def visualize_sampling(world, samples, start, goal, save_path=None):
    img = world.copy()
    for x, y in samples:
        cv2.circle(img, (x,y), 1, (255,0,0), -1)
    cv2.circle(img, start, 5, (0,0,255), -1)
    cv2.circle(img, goal, 5, (0,255,0), -1)
    plt.figure(figsize=(6,6)); plt.imshow(img); plt.axis('off')
    if save_path: plt.savefig(save_path, dpi=300)
    plt.show()


def visualize_connections(world, G, save_path=None):
    img = world.copy()
    for u, v in G.edges():
        cv2.line(img, u, v, (200,200,200), 1)
    for n in G.nodes():
        cv2.circle(img, n, 1, (0,0,255), -1)
    plt.figure(figsize=(6,6)); plt.imshow(img); plt.axis('off')
    if save_path: plt.savefig(save_path, dpi=300)
    plt.show()


def visualize_path(world, G, path, save_path=None):
    img = world.copy()
    # underlying roadmap
    for u, v in G.edges():
        cv2.line(img, u, v, (200,200,200), 1)
    # path overlay
    if path:
        for i in range(len(path)-1):
            cv2.line(img, path[i], path[i+1], (0,0,255), 2)
        cv2.circle(img, path[0], 5, (0,0,255), -1)
        cv2.circle(img, path[-1],5, (0,255,0), -1)
    plt.figure(figsize=(6,6)); plt.imshow(img); plt.axis('off')
    if save_path: plt.savefig(save_path, dpi=300)
    plt.show()

# --- Example Usage ---
def main():
    out = './obprm/'
    os.makedirs(out, exist_ok=True)
    start = (15,15); goal = (250,250)
    world = createNarrowPassageWorld(300,300)
    samples, G, path = build_obprm(world, start, goal, num_samples=100, k=5)
    visualize_sampling(world, samples, start, goal, save_path=os.path.join(out,'1_sampling.png'))
    visualize_connections(world, G, save_path=os.path.join(out,'2_connection.png'))
    visualize_path(world, G, path, save_path=os.path.join(out,'3_path.png'))

if __name__=='__main__':
    main()
