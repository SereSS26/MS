import pygame
import random
import math
import matplotlib.pyplot as plt

# --- PARAMETRI STIINTIFICI (FARA DIACRITICE) ---
# 1. Raport 1:28 (30 lupi la 840 elani) - Sursa: Michigan Tech 2024
# 2. Rata recrutare elani 6% (pui) - Sursa: Michigan Tech 2024
# 3. Consum vegetatie 15kg/zi - Sursa: NPS 2023
# 4. Succes vanatoare medie 0.019/zi - Sursa: ADF&G 2009

pygame.init()

# Constante ecran
WIDTH, HEIGHT = 1200, 800 
FPS = 60 

# Culori Originale
BACKGROUND_COLOR = (20, 20, 30)             
PREY_COLOR = (0, 200, 255)      # Cyan
PREDATOR_COLOR = (255, 60, 60)   # Rosu
HUNTER_COLOR = (150, 150, 150)   # Gri
FOOD_COLOR = (50, 255, 50)      # Verde

# Limitari anti-crash
MAX_PREY = 250 
MAX_PRED = 20

# Parametri calibrati
INIT_PRED = 4 # Am crescut numarul initial pentru a "incepe" mai bine
INIT_PREY = 60 
INIT_FOOD = 50

PREY_BASE_SPEED = 2.0                       
PREDATOR_CHASE_SPEED = 4.5 
MOOSE_REPRO_CHANCE = 0.006 # 6% recrutare pui
MOOSE_METABOLISM = 0.1     # Nevoie hrana
WOLF_METABOLISM = 0.06     # Metabolism redus pentru stabilitate
KILL_CHANCE = 0.5         # Sansa ucidere la contact

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ecosistem Isle Royale 2024: Lup, Elan si Vanator Mobil")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Consolas", 14, bold=True)
PAUSE_FONT = pygame.font.SysFont("Arial", 60, bold=True)

class HistoryManager:
    def __init__(self):
        self.time_steps = []    
        self.prey_pop = []
        self.pred_pop = []
        self.frame_count = 0
    def log(self, prey_count, pred_count):
        if self.frame_count % 60 == 0: 
            self.time_steps.append(self.frame_count // 60)
            self.prey_pop.append(prey_count)
            self.pred_pop.append(pred_count)
        self.frame_count += 1
    def show_final_plots(self):
        if not self.time_steps: return
        plt.figure(figsize=(10, 6))
        plt.plot(self.time_steps, self.prey_pop, label='Elani (Cyan)', color='cyan')
        plt.plot(self.time_steps, self.pred_pop, label='Lupi (Rosu)', color='red')
        plt.title('Evolutia Populatiei sub Presiune Externa (Date 2024)')
        plt.xlabel('Zile')
        plt.ylabel('Populatie')
        plt.legend()
        plt.show()

class Food:
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(50, WIDTH-50), random.uniform(50, HEIGHT-50))
        self.energy = 40.0
    def draw(self): 
        pygame.draw.circle(screen, FOOD_COLOR, (int(self.position.x), int(self.position.y)), 4)

class Agent:
    def __init__(self, position=None, color=PREY_COLOR):
        self.position = position or pygame.math.Vector2(random.uniform(50, WIDTH-50), random.uniform(50, HEIGHT-50))
        self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.color = color
        self.energy = 100.0

    def update_physics(self, speed):
        self.position += self.velocity * speed
        # Ricoșeu margini
        if self.position.x < 20 or self.position.x > WIDTH - 20: self.velocity.x *= -1
        if self.position.y < 20 or self.position.y > HEIGHT - 20: self.velocity.y *= -1

class Prey(Agent):
    def update(self, predators, food_list):
        self.energy -= MOOSE_METABOLISM
        speed = PREY_BASE_SPEED
        # Evitare lupi
        for p in predators:
            if self.position.distance_to(p.position) < 130:
                speed = PREY_BASE_SPEED * 1.6
                self.velocity += (self.position - p.position).normalize() * 0.2
                break
        # Cautare hrana (Brad Balsam)
        if self.energy < 85:
            for f in food_list[:]:
                if self.position.distance_to(f.position) < 15:
                    self.energy = min(100, self.energy + f.energy)
                    food_list.remove(f)
                    break
        self.update_physics(speed)
        return self.energy > 0

class Predator(Agent):
    def update(self, preys):
        self.energy -= WOLF_METABOLISM
        target = None
        min_dist = 300
        for p in preys:
            d = self.position.distance_to(p.position)
            if d < min_dist:
                min_dist = d
                target = p
        
        speed = 2.4
        if target:
            speed = PREDATOR_CHASE_SPEED
            self.velocity += (target.position - self.position).normalize() * 0.3
            # Coliziune ucidere
            if min_dist < 12:
                if random.random() < 0.2: # Sansa de succes la atac
                    preys.remove(target)
                    self.energy = min(150, self.energy + 80)
        
        self.update_physics(speed)
        return self.energy > 0

class Hunter(Agent):
    def __init__(self):
        super().__init__(color=HUNTER_COLOR)
        self.wander_timer = 0

    def update(self, preys, preds):
        # Miscare alandala (Random Walk)
        self.wander_timer -= 1
        if self.wander_timer <= 0:
            self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
            self.wander_timer = random.randint(30, 90)
        
        self.update_physics(1.8) # Viteza omului

        # Vanatoare in raza
        for p in preys[:]:
            if self.position.distance_to(p.position) < 100:
                if random.random() < 0.01: preys.remove(p)
        for pr in preds[:]:
            if self.position.distance_to(pr.position) < 100:
                if random.random() < 0.01: preds.remove(pr)

    def draw(self):
        # Cerc gri pentru om
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), 10)
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), 100, 1)

class Simulation:
    def __init__(self):
        self.prey = [Prey() for _ in range(INIT_PREY)]
        self.preds = [Predator() for _ in range(INIT_PRED)] 
        self.food = [Food() for _ in range(INIT_FOOD)]
        self.hunter = Hunter()
        self.history = HistoryManager()
        self.paused = False
        self.running = True

    def run(self):
        while self.running:
            clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT: self.running = False
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    self.paused = not self.paused

            if not self.paused:
                # Spawn hrana constant
                if len(self.food) < 70 and random.random() < 0.15: self.food.append(Food())
                
                # Reproducere elani (6% recrutare)
                if len(self.prey) < MAX_PREY and random.random() < MOOSE_REPRO_CHANCE:
                    self.prey.append(Prey())
                
                # Logica agenti
                self.prey = [p for p in self.prey if p.update(self.preds, self.food)]
                self.preds = [pr for pr in self.preds if pr.update(self.prey)]
                self.hunter.update(self.prey, self.preds)
                
                # Reproducere lupi (mai frecventa pentru a "incepe" populatia)
                for pr in self.preds:
                    if pr.energy > 125 and len(self.preds) < MAX_PRED:
                        self.preds.append(Predator(position=pr.position + (15,15)))
                        pr.energy = 70

                self.history.log(len(self.prey), len(self.preds))

            self.render()
        pygame.quit()
        self.history.show_final_plots()

    def render(self):
        screen.fill(BACKGROUND_COLOR)
        for f in self.food: f.draw()
        for p in self.prey: pygame.draw.circle(screen, PREY_COLOR, (int(p.position.x), int(p.position.y)), 5)
        for pr in self.preds:
            # Triunghiuri rosii pentru lupi
            angle = pr.velocity.angle_to(pygame.math.Vector2(1, 0))
            pts = [pr.position + pygame.math.Vector2(14, 0).rotate(-angle),
                   pr.position + pygame.math.Vector2(-7, -7).rotate(-angle),
                   pr.position + pygame.math.Vector2(-7, 7).rotate(-angle)]
            pygame.draw.polygon(screen, PREDATOR_COLOR, pts)
        
        self.hunter.draw()

        # UI lateral
        s = pygame.Surface((250, 100)); s.set_alpha(180); s.fill((0,0,0))
        screen.blit(s, (10, 10))
        screen.blit(FONT.render(f"Elani: {len(self.prey)}", True, PREY_COLOR), (20, 25))
        screen.blit(FONT.render(f"Lupi: {len(self.preds)}", True, PREDATOR_COLOR), (20, 45))
        screen.blit(FONT.render(f"Vanator: Mobil (alandala)", True, HUNTER_COLOR), (20, 65))
        screen.blit(FONT.render(f"Recrutare pui: 6%", True, (255,255,255)), (20, 85))

        if self.paused:
            txt = PAUSE_FONT.render("SIMULARE PAUZATA", True, (255, 255, 255))
            screen.blit(txt, txt.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        pygame.display.flip()

if __name__ == "__main__":
    Simulation().run()