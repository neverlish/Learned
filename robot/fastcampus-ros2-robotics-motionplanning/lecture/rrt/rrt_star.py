import numpy as np
import cv2
import matplotlib.pyplot as plt
from scipy.spatial import distance
import os
import shutil

output_dir = './rrt_star/'
try:
    shutil.rmtree(output_dir)
except FileNotFoundError:
    pass
os.makedirs(output_dir, exist_ok=True)

def addRectangle(image, x0, y0, height, width):
    '''Function to add rectangular obstacles to our world. Note that (0,0) corresponds to the top left corner
    of the image'''
    image[y0:y0+height, x0:x0+width, :] = 0
    return image

def addCircle(image, center_x, center_y, radius, colour=(0,0,0), thickness=-1):
    '''Function to add circular obstacles to our world. Note that (0,0) corresponds to the top left corner
    of the image'''
    return cv2.circle(image, (center_x, center_y), radius, colour, thickness)

def addBorders(world, border_thickness=10):
    world[:, :border_thickness, :] = 0  # Left border
    world[:border_thickness, :, :] = 0  # Top border
    world[:, -border_thickness:, :] = 0  # Right border
    world[-border_thickness:, :, :] = 0  # Bottom border
    return world

def createWorld(height, width, start_point, goal_point):
    '''Function to make the world/occupancy grid with a new environment.'''
    # Create an empty space of size heightxwidth
    world = np.uint8(np.full((height, width, 3), 255))
    
    # Add thicker borders to our empty space
    world = addBorders(world, border_thickness=10)

    # Add new rectangular obstacles to the world
    world = addRectangle(world, x0=50, y0=100, height=100, width=30)  # Vertical rectangle in upper-left
    world = addRectangle(world, x0=220, y0=50, height=30, width=60)   # Horizontal rectangle in upper-right
    world = addRectangle(world, x0=100, y0=220, height=60, width=40)  # Rectangle in lower-middle
    
    # Add new circular obstacles to the world
    world = addCircle(center_x=100, center_y=50, radius=15, image=world)   # Circle in upper-middle
    world = addCircle(center_x=200, center_y=150, radius=30, image=world)  # Circle in middle-right
    
    # Mark start and end points on the world
    world = addCircle(image=world, center_x=start_point[0], center_y=start_point[1],
                      radius=5, colour=(0,0,255), thickness=-1)  # Draw a blue circle representing start
    world = addCircle(image=world, center_x=goal_point[0], center_y=goal_point[1],
                      radius=5, colour=(0,255,0), thickness=-1)  # Draw a green circle representing goal

    '''The empty spaces in the world correspond to the points where world[i][j]=255 and obstacles correspond to 
    places where world[i][j]=0'''
    
    return world

def obstacleCount(world):
    return (world == [0, 0, 0]).all(axis=2).sum()

def getFreeSpaces(world):
    return np.array(np.where((world == [255, 255, 255]).all(axis=2))).T 

def rrt_star(start_point, goal_point, world, step_length=10, threshold=5, radius=30):
    obstacle_count = obstacleCount(world)
    free_spaces = getFreeSpaces(world)
    
    tree = [list(start_point)]
    parents = [-1]
    costs = [0.0]

    frame_count = 0
    
    while True:
        rdm_idx = np.random.randint(len(free_spaces))
        x_rand = free_spaces[rdm_idx]
        
        dists = distance.cdist([x_rand], tree)[0]
        nearest_idx = np.argmin(dists)
        x_nearest = np.array(tree[nearest_idx])
        
        direction = x_rand - x_nearest
        norm = np.linalg.norm(direction)
        if norm == 0:
            continue
        
        x_new = x_nearest + step_length * direction / norm
        x_new = x_new.astype(int)
        
        if not (0 <= x_new[0] < world.shape[1] and 0 <= x_new[1] < world.shape[0]):
            continue
        if not np.all(world[x_new[1], x_new[0]] == [255, 255, 255]):
            continue
        
        # Check collision from nearest to new node
        temp_world = np.copy(world)
        cv2.line(temp_world, tuple(x_nearest[::-1]), tuple(x_new[::-1]), (0, 0, 255), 1)
        if obstacleCount(temp_world) != obstacle_count:
            continue
        
        # Find neighbors
        dists = distance.cdist([x_new], tree)[0]
        neighbors = [i for i, d in enumerate(dists) if d <= radius]

        # Choose best parent
        min_cost = costs[nearest_idx] + np.linalg.norm(x_new - x_nearest)
        min_parent = nearest_idx
        for i in neighbors:
            xi = np.array(tree[i])
            temp_world = np.copy(world)
            cv2.line(temp_world, tuple(xi[::-1]), tuple(x_new[::-1]), (0, 0, 255), 1)
            if obstacleCount(temp_world) == obstacle_count:
                cost = costs[i] + np.linalg.norm(x_new - xi)
                if cost < min_cost:
                    min_cost = cost
                    min_parent = i
        
        # Add node
        tree.append(x_new.tolist())
        parents.append(min_parent)
        costs.append(min_cost)
        world = cv2.line(world, tuple(np.array(tree[min_parent])[::-1]), tuple(x_new[::-1]), (255, 0, 0), 1)

        # Rewire neighbors
        for i in neighbors:
            xi = np.array(tree[i])
            temp_world = np.copy(world)
            cv2.line(temp_world, tuple(x_new[::-1]), tuple(xi[::-1]), (0, 0, 255), 1)
            if obstacleCount(temp_world) == obstacle_count:
                new_cost = min_cost + np.linalg.norm(xi - x_new)
                if new_cost < costs[i]:
                    parents[i] = len(tree) - 1
                    costs[i] = new_cost
                    world = cv2.line(world, tuple(x_new[::-1]), tuple(xi[::-1]), (255, 255, 255), 1)
                    world = cv2.line(world, tuple(x_new[::-1]), tuple(xi[::-1]), (0, 0, 255), 1)

        free_spaces = getFreeSpaces(world)
        frame_count += 1
        cv2.imwrite(
            os.path.join(output_dir, f"{frame_count:04d}.png"),
            world,
            [cv2.IMWRITE_PNG_COMPRESSION, 1]  # compression level: 1 (very fast, small file)
        )
        
        if distance.euclidean(x_new, goal_point) <= threshold:
            break

# Define start and end nodes
start_point = (15, 15)
goal_point = (250, 250)

# Initialize and display world
world = createWorld(300, 300, start_point, goal_point)
print("Below is an image of our world.\nBlue dot represents start node,\nGreen dot represents goal node,\n"
      "Black regions represent obstacles\nWhite regions represent empty spaces\n")
plt.figure(figsize=(10, 10))  # Set figure size to 10x10 inches
plt.imshow(world)
plt.axis('off')  # Hide axes for cleaner visualization
plt.savefig('./rrt_star/initial_world.jpg', dpi=300, bbox_inches='tight')
plt.show()
plt.close()  # Close figure to prevent memory leaks

# Call RRT
rrt_star(start_point, goal_point, world, threshold=10, step_length=10)