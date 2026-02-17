"""
Boids 3D simulation (matplotlib)

Salvează ca `boids_3d.py` și rulează:
    pip install numpy matplotlib
    python boids_3d.py

Această versiune folosește matplotlib în 3D pentru a afișa boid-ii ca puncte într-un spațiu 3D.
Include: separare, aliniere, coeziune, viteză variabilă bazată pe densitate locală,
obstacole statice (sferice) și lideri.
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import random

# -----------------------------
# CONFIG
# -----------------------------
NUM_BOIDS = 80
NUM_LEADERS = 2
SPACE_SIZE = 100.0  # cubic space: 0..SPACE_SIZE in each axis
FPS = 30
DT = 1.0 / FPS

# behavior params
SEPARATION_DISTANCE = 6.0
NEIGHBOR_DISTANCE = 18.0
SEPARATION_WEIGHT = 1.6
ALIGNMENT_WEIGHT = 0.9
COHESION_WEIGHT = 0.6
OBSTACLE_WEIGHT = 1.8
MAX_SPEED = 4.0
MIN_SPEED = 0.5
MAX_DENSITY = 12.0
ACCELERATION_FACTOR = 0.06

# obstacles: list of (x,y,z,radius)
OBSTACLES = [
    (40.0, 50.0, 60.0, 8.0),
    (70.0, 25.0, 30.0, 10.0)
]

# -----------------------------
# UTIL
# -----------------------------

def limit_vector(vec, maxlen):
    norm = np.linalg.norm(vec)
    if norm > maxlen and norm > 0:
        return vec / norm * maxlen
    return vec


# -----------------------------
# BOID 3D
# -----------------------------
class Boid3D:
    def __init__(self, position, velocity, is_leader=False):
        self.position = np.array(position, dtype=float)
        self.velocity = np.array(velocity, dtype=float)
        self.is_leader = is_leader
        self.wander_angle = np.random.rand() * 2 * np.pi

    def separation(self, boids, separation_distance=SEPARATION_DISTANCE):
        steer = np.zeros(3)
        count = 0
        for other in boids:
            if other is self:
                continue
            vec = self.position - other.position
            d = np.linalg.norm(vec)
            if 0 < d < separation_distance:
                # invers proporțional cu distanța (mai puternic când e aproape)
                steer += (vec / (d + 1e-6)) * (separation_distance - d)
                count += 1
        if count > 0:
            steer /= count
        return steer

    def alignment(self, boids, neighbor_distance=NEIGHBOR_DISTANCE):
        avg = np.zeros(3)
        count = 0
        for other in boids:
            if other is self:
                continue
            d = np.linalg.norm(self.position - other.position)
            if d < neighbor_distance:
                avg += other.velocity
                count += 1
        if count > 0:
            avg /= count
            return avg - self.velocity
        return np.zeros(3)

    def cohesion(self, boids, neighbor_distance=NEIGHBOR_DISTANCE):
        center = np.zeros(3)
        count = 0
        for other in boids:
            if other is self:
                continue
            d = np.linalg.norm(self.position - other.position)
            if d < neighbor_distance:
                center += other.position
                count += 1
        if count > 0:
            center /= count
            return center - self.position
        return np.zeros(3)

    def avoid_obstacles(self, obstacles, avoid_distance=10.0, avoid_strength=1.0):
        steer = np.zeros(3)
        for (ox, oy, oz, orad) in obstacles:
            vec = self.position - np.array([ox, oy, oz])
            d = np.linalg.norm(vec)
            if d <= 0:
                continue
            threshold = orad + avoid_distance
            if d < threshold:
                steer += (vec / d) * (avoid_strength * (threshold - d))
        return steer

    def local_density(self, boids, neighbor_distance=NEIGHBOR_DISTANCE):
        count = 0
        for other in boids:
            if other is self:
                continue
            if np.linalg.norm(self.position - other.position) < neighbor_distance:
                count += 1
        return count

    def wander(self):
        # mic wander pentru lideri
        self.wander_angle += (np.random.rand() - 0.5) * 0.6
        dir_vec = self.velocity.copy()
        if np.linalg.norm(dir_vec) < 1e-6:
            dir_vec = np.array([1.0, 0.0, 0.0])
        dir_vec = dir_vec / (np.linalg.norm(dir_vec) + 1e-12)
        # small perpendicular jitter
        perp = np.cross(dir_vec, np.array([0.0, 0.0, 1.0]))
        if np.linalg.norm(perp) < 1e-6:
            perp = np.cross(dir_vec, np.array([0.0, 1.0, 0.0]))
        perp = perp / (np.linalg.norm(perp) + 1e-12)
        return perp * np.sin(self.wander_angle) * 0.1

    def update(self, boids, obstacles, leaders=None):
        # compun forțele
        sep = self.separation(boids) * SEPARATION_WEIGHT
        ali = self.alignment(boids) * ALIGNMENT_WEIGHT
        coh = self.cohesion(boids) * COHESION_WEIGHT
        obs = self.avoid_obstacles(obstacles) * OBSTACLE_WEIGHT if obstacles else np.zeros(3)

        follow = np.zeros(3)
        if leaders is not None and not self.is_leader:
            # urmărește media pozițiilor liderilor (simplu)
            avg_lead_pos = np.zeros(3)
            cnt = 0
            for L in leaders:
                if L is self:
                    continue
                avg_lead_pos += L.position
                cnt += 1
            if cnt > 0:
                avg_lead_pos /= cnt
                dir_to_leader = avg_lead_pos - self.position
                d = np.linalg.norm(dir_to_leader)
                if d > 1e-6:
                    follow = (dir_to_leader / d) * 0.05

        wander_force = self.wander() if self.is_leader else np.zeros(3)

        # actualizare viteză aplicând forțele
        self.velocity += (sep + ali + coh + obs + follow + wander_force)

        # viteza țintă în funcție de densitate
        density = self.local_density(boids)
        t = np.clip(density / MAX_DENSITY, 0.0, 1.0)
        target_speed = MAX_SPEED * (1.0 - 0.6 * t)
        target_speed = np.clip(target_speed, MIN_SPEED, MAX_SPEED)

        # interpolez magnitudinea vitezei
        speed = np.linalg.norm(self.velocity)
        if speed > 1e-9:
            dir_norm = self.velocity / speed
            new_speed = speed + (target_speed - speed) * ACCELERATION_FACTOR
            self.velocity = dir_norm * new_speed

        # limitare și bounce pe margini spațiu cubic
        self.limit_speed(MAX_SPEED)
        self.position += self.velocity * DT

        # reflectă la marginile spațiului
        for i in range(3):
            if self.position[i] < 0:
                self.position[i] = 0
                self.velocity[i] *= -1
            elif self.position[i] > SPACE_SIZE:
                self.position[i] = SPACE_SIZE
                self.velocity[i] *= -1

    def limit_speed(self, max_speed):
        s = np.linalg.norm(self.velocity)
        if s > max_speed and s > 1e-9:
            self.velocity = self.velocity / s * max_speed
        elif s < MIN_SPEED:
            if s < 1e-9:
                self.velocity = (np.random.rand(3) - 0.5) * MIN_SPEED
            else:
                self.velocity = self.velocity / s * MIN_SPEED

# -----------------------------
# SETUP
# -----------------------------
boids = []
for i in range(NUM_BOIDS):
    pos = np.random.rand(3) * SPACE_SIZE
    vel = (np.random.rand(3) - 0.5) * 2.0
    is_leader = (i < NUM_LEADERS)
    boids.append(Boid3D(pos, vel, is_leader=is_leader))

# obstacles already in OBSTACLES

# -----------------------------
# PLOTTING
# -----------------------------
fig = plt.figure(figsize=(9, 7))
ax = fig.add_subplot(111, projection='3d')
ax.set_xlim(0, SPACE_SIZE)
ax.set_ylim(0, SPACE_SIZE)
ax.set_zlim(0, SPACE_SIZE)
ax.set_box_aspect([1,1,1])
ax.set_title('Boids 3D - matplotlib')

# scatter pentru boids
scat = ax.scatter([], [], [], s=30)
leader_scat = ax.scatter([], [], [], s=80, c='gold', edgecolors='black')

# desenare obstacole ca puncte mari (vizual simplificat)
obs_scat = ax.scatter([o[0] for o in OBSTACLES], [o[1] for o in OBSTACLES], [o[2] for o in OBSTACLES],
                      s=[(o[3]*20) for o in OBSTACLES], c='gray', alpha=0.4)

# funcție de initializare
def init():
    scat._offsets3d = ([], [], [])
    leader_scat._offsets3d = ([], [], [])
    return scat, leader_scat

# update frame
def update(frame):
    leaders = [b for b in boids if b.is_leader]
    for b in boids:
        b.update(boids, OBSTACLES, leaders)

    xs = [b.position[0] for b in boids if not b.is_leader]
    ys = [b.position[1] for b in boids if not b.is_leader]
    zs = [b.position[2] for b in boids if not b.is_leader]

    lx = [b.position[0] for b in boids if b.is_leader]
    ly = [b.position[1] for b in boids if b.is_leader]
    lz = [b.position[2] for b in boids if b.is_leader]

    # actualizez scatter-uri
    scat._offsets3d = (xs, ys, zs)
    leader_scat._offsets3d = (lx, ly, lz)

    # culoare bazată pe viteză pentru boids non-leader
    speeds = [np.linalg.norm(b.velocity) for b in boids if not b.is_leader]
    # normalizez la [0,1]
    maxs = max(speeds) if len(speeds) > 0 else 1.0
    colors = []
    for s in speeds:
        t = np.clip(s / maxs, 0.0, 1.0)
        colors.append((t, 0.2 * (1 - abs(t-0.5)*2), 1-t))
    scat.set_color(colors)

    return scat, leader_scat

ani = FuncAnimation(fig, update, init_func=init, frames=10000, interval=1000*DT, blit=False)

plt.show()
