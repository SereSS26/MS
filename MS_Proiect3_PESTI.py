import pygame
import random
import math
import matplotlib.pyplot as plt

# --- CONFIGURARE BAZATA PE DATE STIINTIFICE ---
# Referinta 1 (PMC6364652): Viteze (v_p=0.13, v_t=0.4 m/s)
#https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6364652/
# Referinta 2 (arXiv:2507.09992v1): Unghi senzori 120 grade, Metabolism c_b=5e-5
#https://arxiv.org/abs/2507.09992
# Referinta 3 (PMC3081571): Raport populatie initial (~3:1 sau 4:1)
#https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3081571/

WIDTH, HEIGHT = 1000, 700
FPS = 60

# Parametri initiali (Scenariul 1)
PREY_SPEED = 3.5          # Bazat pe Ref 1
PREDATOR_SPEED = 2.4      # Bazat pe Ref 1
VISION_ANGLE = 120        # Unghi senzori Ref 2
MOUTH_RANGE = 60          # Deschidere gura standard Ref 2
METABOLISM_BASE = 0.05    # Scadere energie per frame Ref 2

SCENARIO = 1

# Culori
WATER_COLOR = (10, 25, 45)
PREY_COLOR = (30, 144, 255)   
PRED_COLOR = (255, 60, 60)    
TEXT_COLOR = (255, 255, 255)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simulare Lab 9 | Taste: 1, 2 pentru Scenarii | SPACE: Pauza")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Arial", 16, bold=True)

class History:
    def __init__(self):
        self.prey = []
        self.preds = []
        self.time = []
        self.count = 0
    def log(self, p_count, pr_count):
        if self.count % 30 == 0:
            self.prey.append(p_count)
            self.preds.append(pr_count)
            self.time.append(self.count // 60)
        self.count += 1

class Agent:
    def __init__(self, color, speed):
        self.pos = pygame.math.Vector2(random.randint(50, WIDTH-50), random.randint(50, HEIGHT-50))
        self.vel = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.color = color
        self.speed = speed
        self.energy = 100.0

    def move(self):
        self.pos += self.vel * self.speed
        if self.pos.x < 0 or self.pos.x > WIDTH: self.vel.x *= -1
        if self.pos.y < 0 or self.pos.y > HEIGHT: self.vel.y *= -1
        self.pos.x = max(0, min(self.pos.x, WIDTH))
        self.pos.y = max(0, min(self.pos.y, HEIGHT))

class Prey(Agent):
    def __init__(self):
        super().__init__(PREY_COLOR, PREY_SPEED)

    def update(self, predators):
        for p in predators:
            dist = self.pos.distance_to(p.pos)
            if dist < 150:
                dir_to_pred = (p.pos - self.pos).normalize()
                angle = self.vel.angle_to(dir_to_pred)
                if abs(angle) < VISION_ANGLE / 2: #
                    self.vel = (self.pos - p.pos).normalize() 
        self.move()

class Predator(Agent):
    def __init__(self, speed):
        super().__init__(PRED_COLOR, speed)

    def update(self, preys, current_mouth_range):
        self.energy -= METABOLISM_BASE #
        target = None
        min_dist = 250
        
        for p in preys:
            dist = self.pos.distance_to(p.pos)
            if dist < min_dist:
                min_dist = dist
                target = p
        
        if target:
            dir_to_prey = (target.pos - self.pos).normalize()
            self.vel = (self.vel + dir_to_prey * 0.1).normalize()
            
            if min_dist < 20:
                angle_to_prey = self.vel.angle_to(dir_to_prey)
                if abs(angle_to_prey) < current_mouth_range / 2: #
                    if target in preys: preys.remove(target)
                    self.energy = min(150, self.energy + 50) 
        self.move()

def main():
    global SCENARIO, MOUTH_RANGE, PREDATOR_SPEED
    preys = [Prey() for _ in range(40)]
    preds = [Predator(PREDATOR_SPEED) for _ in range(12)]
    history = History()
    running = True
    paused = False

    while running:
        screen.fill(WATER_COLOR)
        for event in pygame.event.get():
            if event.type == pygame.QUIT: 
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                # --- SCHIMBARE SCENARII DIN TASTE ---
                if event.key == pygame.K_1:
                    SCENARIO = 1
                    MOUTH_RANGE = 60
                    PREDATOR_SPEED = 2.4
                    for pr in preds: pr.speed = PREDATOR_SPEED
                if event.key == pygame.K_2:
                    SCENARIO = 2
                    MOUTH_RANGE = 90 # Gura mai mare
                    PREDATOR_SPEED = 2.8 # Viteza mai mare
                    for pr in preds: pr.speed = PREDATOR_SPEED

        if not paused:
            for p in preys: p.update(preds)
            for pr in preds[:]:
                pr.update(preys, MOUTH_RANGE)
                if pr.energy <= 0: preds.remove(pr)
                elif pr.energy > 130: 
                    child = Predator(PREDATOR_SPEED)
                    child.pos = pygame.math.Vector2(pr.pos)
                    preds.append(child)
                    pr.energy = 80
            
            if random.random() < 0.05 and len(preys) < 100:
                preys.append(Prey())

            history.log(len(preys), len(preds))

        # --- DESENARE ---
        for p in preys: 
            pygame.draw.circle(screen, p.color, (int(p.pos.x), int(p.pos.y)), 5)
        
        for pr in preds: 
            nose = pr.pos + pr.vel * 15
            left_wing = pr.pos + pr.vel.rotate(140) * 10
            right_wing = pr.pos + pr.vel.rotate(-140) * 10
            pygame.draw.polygon(screen, pr.color, [nose, left_wing, right_wing])
            
            # Vizualizare unghi atac (Gura)
            if not paused:
                end_l = pr.pos + pr.vel.rotate(MOUTH_RANGE/2) * 20
                end_r = pr.pos + pr.vel.rotate(-MOUTH_RANGE/2) * 20
                pygame.draw.line(screen, (70, 70, 70), pr.pos, end_l, 1)
                pygame.draw.line(screen, (70, 70, 70), pr.pos, end_r, 1)

        # UI
        status = "RULARE" if not paused else "PAUZA"
        info_txt = f"Scenariu: {SCENARIO} | Prada: {len(preys)} | Pradatori: {len(preds)} | {status}"
        txt = FONT.render(info_txt, True, TEXT_COLOR)
        screen.blit(txt, (20, 20))
        instr_txt = FONT.render("Taste: [1] Scenariu Standard | [2] Scenariu Evolutie (Gura si Viteza)", True, (150, 150, 150))
        screen.blit(instr_txt, (20, 45))
        
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

    # Graficul final
    plt.figure(figsize=(10, 5))
    plt.plot(history.time, history.prey, label="Prada (Albastru)", color="blue")
    plt.plot(history.time, history.preds, label="Pradatori (Rosu)", color="red")
    plt.title(f"Dinamica Populatiei - Scenariul {SCENARIO}")
    plt.xlabel("Timp (secunde)")
    plt.ylabel("Numar Indivizi")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.show()

if __name__ == "__main__":
    main()