import pygame
import random
import matplotlib.pyplot as plt

# --- PARAMETRI ȘTIINȚIFICI ---
# Sursa 1: Piyush et al. (2023) - Fatalitate 3.29%, Recuperare 14 zile
# Sursa 2: Talic et al. (2021) - Măști (Risc redus cu 53%)
# Sursa 3: Helsinki University (2024) - Vaccin (Eficacitate ~72%)

pygame.init()
WIDTH, HEIGHT = 1000, 700
FPS = 60

# Culori
BG_COLOR = (20, 20, 25)
S_COLOR = (100, 150, 255) # Sănătos (Albastru)
I_COLOR = (255, 80, 80)   # Bolnav (Roșu)
V_COLOR = (200, 100, 255) # Vaccinat (Violet)
R_COLOR = (80, 200, 120)  # Vindecat (Verde)
D_COLOR = (60, 60, 60)    # Mort (Gri)
MASK_DOT_COLOR = (255, 255, 255) # Punct alb pentru mască

# Setări model
POPULATION_SIZE = 150
AGENT_RADIUS = 6
INFECTION_RADIUS = 18 
RECOVERY_TIME = 14 * FPS 
CFR_RATE = 3.29          # Case Fatality Rate (Sursa 1)
BASE_INFECT_PROB = 6.0   
MASK_EFFICIENCY = 0.47   # Rămâne 47% din risc (Sursa 2)
VACCINE_EFFICIENCY = 0.28 # Rămâne 28% din risc (Eficacitate 72% - Sursa 3)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Final Project: COVID-19 Real-world Simulation")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Arial", 16, bold=True)

class Agent:
    def __init__(self, state=0, wears_mask=False):
        self.pos = pygame.math.Vector2(random.uniform(20, WIDTH-20), random.uniform(20, HEIGHT-20))
        self.vel = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.state = state # 0:S, 1:I, 2:V, 3:R, 4:D
        self.wears_mask = wears_mask
        self.days_infected = 0
        self.speed = 2.0

    def move(self):
        if self.state == 4: return
        self.pos += self.vel * self.speed
        if self.pos.x <= 0 or self.pos.x >= WIDTH: self.vel.x *= -1
        if self.pos.y <= 0 or self.pos.y >= HEIGHT: self.vel.y *= -1

    def update_health(self):
        if self.state == 1:
            self.days_infected += 1
            if self.days_infected > RECOVERY_TIME:
                if random.uniform(0, 100) < CFR_RATE:
                    self.state = 4 # Mort
                else:
                    self.state = 3 # Vindecat (Imun natural)

    def draw(self, surface):
        color = S_COLOR
        if self.state == 1: color = I_COLOR
        elif self.state == 2: color = V_COLOR
        elif self.state == 3: color = R_COLOR
        elif self.state == 4: color = D_COLOR
        
        pygame.draw.circle(surface, color, (int(self.pos.x), int(self.pos.y)), AGENT_RADIUS)
        if self.wears_mask and self.state != 4:
            pygame.draw.circle(surface, MASK_DOT_COLOR, (int(self.pos.x), int(self.pos.y)), 2)

class Simulation:
    def __init__(self):
        self.history = {'S': [], 'I': [], 'V': [], 'D': []}
        self.scenario_name = "Selectați un scenariu"
        self.agents = []

    def reset(self, mask_cov, vac_cov, name):
        self.scenario_name = name
        self.history = {'S': [], 'I': [], 'V': [], 'D': []}
        self.agents = []
        for _ in range(POPULATION_SIZE):
            m = random.random() < mask_cov
            v = random.random() < vac_cov
            state = 2 if v else 0
            self.agents.append(Agent(state, m))
        for i in range(5): self.agents[i].state = 1 # Bolnavi inițiali

    def handle_infections(self):
        infected = [a for a in self.agents if a.state == 1]
        for i in infected:
            for other in self.agents:
                if other.state in [0, 2] and i.pos.distance_to(other.pos) < INFECTION_RADIUS:
                    chance = BASE_INFECT_PROB
                    if other.wears_mask: chance *= MASK_EFFICIENCY # Sursa 2
                    if other.state == 2: chance *= VACCINE_EFFICIENCY # Sursa 3
                    if random.uniform(0, 100) < chance:
                        other.state = 1

    def log_data(self):
        self.history['S'].append(sum(1 for a in self.agents if a.state == 0))
        self.history['I'].append(sum(1 for a in self.agents if a.state == 1))
        self.history['V'].append(sum(1 for a in self.agents if a.state == 2))
        self.history['D'].append(sum(1 for a in self.agents if a.state == 4))

    def run(self):
        running = True
        while running:
            screen.fill(BG_COLOR)
            for event in pygame.event.get():
                if event.type == pygame.QUIT: running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_1: self.reset(0, 0, "Spread Liber")
                    if event.key == pygame.K_2: self.reset(0.7, 0.5, "Măști + Vaccin")

            if self.agents:
                self.handle_infections()
                for a in self.agents:
                    a.move()
                    a.update_health()
                    a.draw(screen)
                self.log_data()

            screen.blit(FONT.render(f"Scenariu: {self.scenario_name}", True, (255,255,255)), (20, 20))
            screen.blit(FONT.render("[1] Fără Protecție | [2] Măști (70%) + Vaccin (50%)", True, (255,255,255)), (20, 40))
            pygame.display.flip()
            clock.tick(FPS)
        pygame.quit()
        self.plot()

    def plot(self):
        plt.figure(figsize=(10, 6))
        plt.plot(self.history['S'], label='Sănătoși (Susceptibili)', color='blue')
        plt.plot(self.history['I'], label='Bolnavi (Infectați)', color='red')
        plt.plot(self.history['V'], label='Vaccinați', color='purple')
        plt.plot(self.history['D'], label='Morți (Decedați)', color='black')
        plt.title(f"Rezultate Final Simulation: {self.scenario_name}")
        plt.xlabel("Timp (Frame-uri)")
        plt.ylabel("Număr de Agenți")
        plt.legend()
        plt.grid(True)
        plt.show()

if __name__ == "__main__":
    Simulation().run()